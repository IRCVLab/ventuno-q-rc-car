package lab.ircv.ventuno.fpv;

import android.app.Activity;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.SystemClock;
import android.view.Gravity;
import android.view.View;
import android.widget.*;
import org.json.*;
import java.util.Locale;

/** Calibration has its own connection. It never publishes manual throttle or starts the AI. */
final class AlignmentPanel {
    private static final int WHITE=0xfff4fafc, MINT=0xff85ebd6, MUTED=0xffafc5cf, DARK=0xff12232b;
    private final Activity host;
    private final LinearLayout panel;
    private final TextView value, stage, sample, axis;
    private final Button run;
    private FpvLink link;
    private long pendingUntil;
    private String last="";
    private boolean busy;
    private int pulse;
    private int dp(int n){return Math.round(n*host.getResources().getDisplayMetrics().density);}
    private GradientDrawable bg(int color){
        GradientDrawable g=new GradientDrawable();g.setColor(color);g.setCornerRadius(dp(10));return g;
    }
    private TextView label(int size,int color,boolean strong){
        TextView v=new TextView(host);v.setTextColor(color);v.setTextSize(size);
        v.setTypeface(Typeface.create("sans-serif",strong?Typeface.BOLD:Typeface.NORMAL));
        v.setGravity(Gravity.CENTER_VERTICAL);
        panel.addView(v,new LinearLayout.LayoutParams(-1,-2));
        return v;
    }
    AlignmentPanel(Activity a,FrameLayout root,ImageView video){
        host=a;
        int width=Math.min(330,Math.max(250,a.getResources().getConfiguration().screenWidthDp*43/100));
        FrameLayout.LayoutParams vid=(FrameLayout.LayoutParams)video.getLayoutParams();
        vid.rightMargin=dp(width+12);vid.topMargin=dp(48);video.setLayoutParams(vid);
        ScrollView scroll=new ScrollView(a);
        scroll.setBackground(bg(0xf512232b));
        panel=new LinearLayout(a);panel.setOrientation(LinearLayout.VERTICAL);
        panel.setPadding(dp(12),dp(8),dp(12),dp(10));scroll.addView(panel);
        FrameLayout.LayoutParams place=new FrameLayout.LayoutParams(dp(width),-1,Gravity.RIGHT);
        place.topMargin=dp(52);place.bottomMargin=dp(6);place.rightMargin=dp(6);root.addView(scroll,place);
        stage=label(15,MINT,true);
        value=label(17,WHITE,true);
        sample=label(12,MUTED,false);
        axis=label(12,MUTED,false);
        TextView guide=label(12,MUTED,false);
        guide.setPadding(0,dp(8),0,0);
        guide.setText("시작하면 차가 앞뒤로 움직입니다. 평평하고 무늬가 있는 바닥에서 앞뒤·양옆을 비우세요.\n\n최대 9회 왕복 · 2회 연속 직진 시 자동 저장\n중단하거나 실패하면 기존 값을 유지합니다.");
        run=new Button(a);run.setAllCaps(false);run.setTextSize(15);run.setTextColor(DARK);
        run.setPadding(0,0,0,0);
        FrameLayout.LayoutParams stop=new FrameLayout.LayoutParams(-1,dp(54),Gravity.BOTTOM|Gravity.LEFT);
        stop.leftMargin=dp(8);stop.bottomMargin=dp(8);stop.rightMargin=dp(width+18);
        root.addView(run,stop);
        run.setOnClickListener(v->issue(busy || pendingUntil>SystemClock.elapsedRealtime()?2:4,0));
        update(null,false,false);
    }
    private void issue(int op,int arg){
        if(link!=null && link.requestAlignment(op,arg)){
            pendingUntil=SystemClock.elapsedRealtime()+450;
            if(op==4){busy=true;run.setText("즉시 정지");run.setBackground(bg(0xffff897c));}
        }
    }
    private String message(String s){
        switch(s){
            case "wait":case "setup":return "보드 연결 확인 중";
            case "idle":return "차량 보정 준비";
            case "check":return "전방 특징점 확인 중";
            case "adjust":return "서보 정렬 중";
            case "forward":return "전진 측정";
            case "return":return "후진 측정";
            case "estimate":return "영상 이동량 분석";
            case "saving":return "보정값 저장 중";
            case "saved":return "보정 저장 완료";
            case "cancel":return "정지 · 기존 중립 복귀";
            case "texture":case "parallax":case "uncertain":case "vision":return "특징점 부족 · 바닥 무늬와 조명 확인";
            case "camera":return "영상 지연 · 카메라 확인";
            case "signal":return "D9 신호 이상 · 구동 차단";
            case "camera_mount":return "카메라 장착 방향 확인";
            case "traction":case "disagree":case "bump":return "측정 불일치 · 미끄러짐과 노면 확인";
            case "encoder":case "timeout":return "바퀴 회전과 전원 확인";
            case "space":return "복귀 거리 초과 · 위치 확인";
            case "restore_center":return "정지 · 기존 중립으로 복귀 중";
            case "limit":return "보정 한계 · 기존값 유지";
            case "mechanical":return "조향 반응 부족 · 기존값 유지";
            case "convergence":return "수렴하지 않아 기존값 유지";
            case "save":case "restore":return "중립 저장 상태 확인 필요";
            default:return "정지 · 차량 응답 확인";
        }
    }
    private static void enable(Button b,boolean ok){b.setEnabled(ok);b.setAlpha(ok?1f:.4f);}
    void update(FpvLink next,boolean ready,boolean live){
        if(link!=next){
            link=next;last="";pendingUntil=0;busy=false;pulse=0;
        }
        boolean connected=link!=null && link.controllerReady;
        panel.setVisibility(connected?View.VISIBLE:View.INVISIBLE);
        run.setVisibility(connected?View.VISIBLE:View.INVISIBLE);
        if(!connected)return;
        long now=SystemClock.elapsedRealtime();
        String report=link.alignmentReport;
        if(report.isEmpty())stage.setText(link.alignmentAvailable?"보정 연결 중":"보드 보정 서비스 확인");
        if(!report.isEmpty() && !report.equals(last)){
            try {
                JSONObject r=new JSONObject(report);
                pulse=r.getInt("center");int saved=r.getInt("saved");
                busy=r.getBoolean("busy");
                int round=r.optInt("n");
                stage.setText((round>0?round+" / 9   ":"")+message(r.getString("stage")));
                value.setText(pulse>0?"명령 "+pulse+" · D9 "+(r.optInt("d9")>0?r.optInt("d9")+" µs":"확인 중"):"restore".equals(r.optString("stage"))?"중립 복귀 확인 불가":"중립 읽는 중");
                double yaw=r.optDouble("yaw",Double.NaN);
                sample.setText(Double.isNaN(yaw)?"저장 "+saved+" µs · 전방 왼쪽 카메라":
                    String.format(Locale.KOREA,"%d µs · %s %.2f°/100카운트 · %d점",r.optInt("measured",pulse),yaw>0?"우":"좌",Math.abs(yaw),r.optInt("k")));
                JSONArray offset=r.optJSONArray("axis");
                axis.setText(offset==null?"카메라 정렬 전":String.format(Locale.KOREA,"전방축 보정   X %+.1f   Y %+.1f px",offset.optDouble(0),offset.optDouble(1)));
                last=report;
            }catch(JSONException ignored){return;}
        }
        boolean idle=ready && !busy && now>=pendingUntil && pulse>0;
        boolean stop=busy || now<pendingUntil;
        enable(run,stop || (idle && live));
        String text=stop?"즉시 정지":"자동 보정 시작";
        if(!text.contentEquals(run.getText())){
            run.setText(text);run.setBackground(bg(stop?0xffff897c:MINT));
        }
    }
}
