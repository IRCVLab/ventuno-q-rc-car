package lab.ircv.ventuno.fpv;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.view.MotionEvent;
import android.view.View;

final class AxisView extends View {
    private final boolean vertical;
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF rail = new RectF();
    private final float density;
    private final Runnable changed;
    private int pointer = -1;
    private float origin;
    private int value;

    AxisView(Context context, boolean vertical, Runnable changed) {
        super(context);
        this.vertical = vertical;
        this.changed = changed;
        density = getResources().getDisplayMetrics().density;
        setContentDescription(vertical ? "전진 후진 레버" : "좌우 조향 레버");
        setClickable(true);
    }

    int value() {
        return value;
    }

    void reset() {
        pointer = -1;
        update(0);
    }

    private void update(int next) {
        if (next == value) return;
        value = next;
        invalidate();
        changed.run();
    }

    private float travel() {
        return Math.max(22 * density, ((vertical ? getHeight() : getWidth()) - 80 * density) / 2);
    }

    @Override public boolean onTouchEvent(MotionEvent event) {
        if (!isEnabled()) return false;
        int action = event.getActionMasked();
        if (action == MotionEvent.ACTION_DOWN) {
            pointer = event.getPointerId(0);
            origin = vertical ? event.getY() : event.getX();
            return true;
        }
        if (action == MotionEvent.ACTION_MOVE) {
            int index = event.findPointerIndex(pointer);
            if (index < 0) {
                reset();
                return true;
            }
            float delta = vertical ? origin - event.getY(index) : event.getX(index) - origin;
            float fraction = Math.max(-1f, Math.min(1f, delta / travel()));
            float magnitude = Math.max(0, (Math.abs(fraction) - .07f) / .93f);
            update(Math.round(Math.copySign(magnitude * 100, fraction)));
        } else if (action == MotionEvent.ACTION_UP || action == MotionEvent.ACTION_CANCEL ||
                (action == MotionEvent.ACTION_POINTER_UP && event.getPointerId(event.getActionIndex()) == pointer)) {
            reset();
            if (action == MotionEvent.ACTION_UP) performClick();
        }
        return true;
    }

    @Override public boolean performClick() {
        return super.performClick();
    }

    @Override protected void onDraw(Canvas canvas) {
        float cx = getWidth() / 2f;
        float cy = (getHeight() - 24 * density) / 2f;
        float limit = travel();
        float knob = 19 * density;
        if (vertical) {
            rail.set(cx - knob, cy - limit - knob, cx + knob, cy + limit + knob);
        } else {
            rail.set(cx - limit - knob, cy - knob, cx + limit + knob, cy + knob);
        }
        paint.setColor(0xD2151922);
        canvas.drawRoundRect(rail, knob, knob, paint);
        paint.setColor(0x94B7CED5);
        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeWidth(density);
        canvas.drawRoundRect(rail, knob, knob, paint);
        paint.setStyle(Paint.Style.FILL);

        paint.setColor(0x779FC3CD);
        for (int tick = -2; tick <= 2; tick++) {
            float offset = tick * limit / 2;
            float mark = (tick == 0 ? 9 : 5) * density;
            if (vertical) canvas.drawRect(cx - mark, cy + offset - density, cx + mark, cy + offset + density, paint);
            else canvas.drawRect(cx + offset - density, cy - mark, cx + offset + density, cy + mark, paint);
        }
        float distance = limit * value / 100;
        float x = vertical ? cx : cx + distance;
        float y = vertical ? cy - distance : cy;
        paint.setColor(isEnabled() ? (vertical ? 0xFF8EE5EA : 0xFFF3C48C) : 0xFF74838F);
        canvas.drawCircle(x, y, knob - 2 * density, paint);
        paint.setColor(0xFF15202A);
        paint.setStrokeWidth(2 * density);
        for (int mark = -1; mark <= 1; mark++) {
            float d = mark * 4 * density;
            if (vertical) canvas.drawLine(x - 6 * density, y + d, x + 6 * density, y + d, paint);
            else canvas.drawLine(x + d, y - 6 * density, x + d, y + 6 * density, paint);
        }

        paint.setColor(Color.WHITE);
        paint.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        paint.setTextAlign(Paint.Align.CENTER);
        paint.setTextSize(12 * density);
        String label = vertical ? "전진 / 후진" : "좌 / 우 조향";
        paint.setShadowLayer(3 * density, 0, density, Color.BLACK);
        canvas.drawText(label, cx, getHeight() - 6 * density, paint);
        paint.clearShadowLayer();
    }
}
