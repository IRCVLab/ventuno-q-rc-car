package lab.ircv.ventuno.fpv;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.widget.*;

public final class HomeActivity extends Activity {
    private int dp(int i) {return Math.round(i*getResources().getDisplayMetrics().density);}
    private TextView text(String s,int size,int color,boolean strong){
        TextView t=new TextView(this);
        t.setText(s);t.setTextSize(size);t.setTextColor(color);
        t.setTypeface(Typeface.create("sans-serif",strong?Typeface.BOLD:Typeface.NORMAL));
        return t;
    }
    private void choice(LinearLayout row,boolean ai){
        LinearLayout card=new LinearLayout(this);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setGravity(Gravity.CENTER_VERTICAL);
        card.setPadding(dp(20),dp(8),dp(20),dp(8));
        int ink=ai?0xff092227:0xfff0f7fa;
        GradientDrawable bg=new GradientDrawable();
        bg.setColor(ai?0xff8ee5ea:0xff1b303b);bg.setCornerRadius(dp(18));card.setBackground(bg);
        card.setForeground(getDrawable(android.R.drawable.list_selector_background));
        String name=ai?"AI 에이전트":"앱 조종";
        TextView title=text(name,21,ink,true);
        card.addView(title);
        TextView desc=text(ai?"전방 카메라로 주행 · 기본 OFF":"두 레버로 직접 운전",13,ai?0xff245257:0xffadc3ce,false);
        desc.setPadding(0,dp(8),0,0);card.addView(desc);
        card.setContentDescription(name);card.setFocusable(true);
        card.setOnClickListener(v->startActivity(new Intent(this,MainActivity.class).putExtra("ai",ai)));
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,dp(116),1);
        if(ai)lp.leftMargin=dp(14);
        row.addView(card,lp);
    }
    @Override public void onCreate(Bundle b){
        super.onCreate(b);
        LinearLayout body=new LinearLayout(this);
        body.setGravity(Gravity.CENTER_VERTICAL);body.setOrientation(LinearLayout.VERTICAL);
        body.setBackgroundColor(0xff0c161d);
        int width=getResources().getConfiguration().screenWidthDp;
        int side=dp(Math.max(24,(width-710)/2));
        body.setPadding(side,dp(10),side,dp(10));
        TextView brand=text("VENTUNO   /   FPV",13,0xff8ee5ea,true);
        brand.setLetterSpacing(.12f);body.addView(brand);
        TextView heading=text("주행 모드 선택",26,0xfff0f7fa,true);
        heading.setPadding(0,dp(7),0,dp(20));body.addView(heading);
        LinearLayout row=new LinearLayout(this);choice(row,false);choice(row,true);
        body.addView(row,new LinearLayout.LayoutParams(-1,-2));
        TextView cal=text("자동 보정    /    서보 중립 · 카메라 정렬     ›",16,0xff8ee5ea,true);
        cal.setGravity(Gravity.CENTER_VERTICAL);
        cal.setPadding(dp(18),0,dp(18),0);
        cal.setFocusable(true);
        GradientDrawable border=new GradientDrawable();
        border.setCornerRadius(dp(14));border.setStroke(dp(1),0xff38616b);border.setColor(0xff12242c);
        cal.setBackground(border);
        cal.setForeground(getDrawable(android.R.drawable.list_selector_background));
        cal.setOnClickListener(v->startActivity(new Intent(this,MainActivity.class).putExtra("alignment",true)));
        LinearLayout.LayoutParams c=new LinearLayout.LayoutParams(-1,dp(54));c.topMargin=dp(12);body.addView(cal,c);
        ScrollView scroll=new ScrollView(this);scroll.setFillViewport(true);scroll.addView(body);
        setContentView(scroll);
    }
    @Override public void onWindowFocusChanged(boolean focus){
        super.onWindowFocusChanged(focus);
        if(focus)getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_FULLSCREEN|View.SYSTEM_UI_FLAG_HIDE_NAVIGATION|View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
    }
}
