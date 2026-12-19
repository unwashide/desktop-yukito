package dev.unwashide.yukino;

import android.content.Context;
import android.graphics.*;
import android.os.SystemClock;
import android.view.View;
import java.util.Random;

// Night skyline in logical pixels. All the character frames come from the desktop atlas.
final class Scene extends View {
  final Atlas.Player actor;
  final Paint p = new Paint();
  final Path mask = new Path();
  final float d;
  Bitmap sky;
  int size = 88, sequence;
  boolean active;
  final String[] poses = {"smile", "tea", "hair", "read", "arms", "annoyed", "idle"};
  long end;

  Scene(Context context) {
    super(context);
    actor = new Atlas.Player(context);
    d = getResources().getDisplayMetrics().density;
    setContentDescription("Юкино на крыше. Коснись, чтобы сменить позу");
    setOnClickListener(
        v -> {
          long now = SystemClock.uptimeMillis();
          actor.play(poses[sequence++ % poses.length], now);
          end = now + 7200;
          invalidate();
        });
  }

  final Runnable next = this::invalidate;

  void active(boolean value) {
    active = value;
    removeCallbacks(next);
    if (value) invalidate();
  }

  void block(Canvas c, int color, int x, int y, int w, int h) {
    p.setColor(color);
    c.drawRect(x, y, x + w, y + h, p);
  }

  @Override
  protected void onSizeChanged(int width, int height, int oldW, int oldH) {
    if (width == 0 || height == 0) return;
    mask.reset();
    mask.addRoundRect(0, 0, width, height, d * 21, d * 21, Path.Direction.CW);
    int h = 100, w = Math.max(1, Math.round(width * (float) h / height));
    sky = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
    Canvas c = new Canvas(sky);
    Random r = new Random(350);
    p.setShader(
        new LinearGradient(
            0,
            0,
            0,
            85,
            new int[] {0xff24264c, 0xff645d9a, 0xffcc97c5, 0xffffc1ab},
            new float[] {0, .52f, .83f, 1},
            Shader.TileMode.CLAMP));
    c.drawPaint(p);
    p.setShader(null);
    for (int i = 0; i < w / 3; i++) {
      int x = r.nextInt(w), y = r.nextInt(54);
      block(c, 0xbbeee4ff, x, y, 1, 1);
      if (i % 14 == 0) {
        block(c, 0x80fffaff, x - 1, y, 3, 1);
        block(c, 0x80fffaff, x, y - 2, 1, 5);
      }
    }
    int mx = (int) (w * .80), my = 23;
    p.setShader(new RadialGradient(mx, my, 26, 0x60ffe1bc, 0x00fff5da, Shader.TileMode.CLAMP));
    c.drawPaint(p);
    p.setShader(null);
    for (int i = -10; i <= 10; i++)
      for (int j = -10; j <= 10; j++)
        if (i * i + j * j <= 100 && (i - 4) * (i - 4) + (j + 4) * (j + 4) > 87)
          block(c, 0xffffedcc, mx + i, my + j, 1, 1);
    for (int i = 0; i < 13; i++)
      block(
          c,
          0x66ffd4e3,
          r.nextInt(w) - 12,
          44 + r.nextInt(24),
          6 + r.nextInt(34),
          1 + r.nextInt(2));
    for (int layer = 0; layer < 2; layer++) {
      for (int x = -4; x < w; ) {
        int b = 6 + r.nextInt(14), y = 64 + layer * 10 - r.nextInt(18);
        int col = layer == 0 ? 0xff675c91 : 0xff393863;
        block(c, col, x, y, b, 100 - y);
        if (r.nextBoolean()) {
          block(c, col, x + 2, y - 3, 4, 4);
          block(c, col, x + 4, y - 10, 1, 9);
        }
        for (int l = x + 2; l < x + b - 1; l += 4)
          for (int k = y + 3; k < 87; k += 5)
            if (r.nextInt(4) == 0) block(c, r.nextBoolean() ? 0xfff2baad : 0xffaba5db, l, k, 2, 2);
        x += b + 1;
      }
    }
    for (int x = 0; x < w; x += 18) block(c, 0xff222340, x, 72, 1, 20);
    block(c, 0xff24233f, 0, 72, w, 2);
    block(c, 0xff24233f, 0, 81, w, 1);
    block(c, 0xff17192d, 0, 89, w, 11);
    block(c, 0xffaf96c9, 0, 89, w, 1);
    block(c, 0xff474264, 0, 90, w, 2);
    for (int x = 4; x < w; x += 24) block(c, 0xff0e1021, x, 90, 1, 2);
    for (int i = 0; i < 13; i++)
      block(c, 0xff343353, r.nextInt(w), 94 + r.nextInt(6), 2 + r.nextInt(16), 1);
    for (int i = 0; i < 17; i++)
      block(c, ((255 - i * 14) << 24) | 0x00ffecda, w / 5 + i, 27 - i / 2, 1, 1);
  }

  final Rect box = new Rect();

  @Override
  protected void onDraw(Canvas c) {
    if (sky == null) return;
    long t = SystemClock.uptimeMillis();
    if (actor.finished(t) || (actor.state.equals("read") && t > end)) actor.play("idle", t);
    if (actor.state.equals("idle") && actor.index == 0 && t > end) {
      if (end > 0) actor.play("blink", t);
      end = t + 4300;
    }
    box.set(0, 0, getWidth(), getHeight());
    c.clipPath(mask);
    p.setAlpha(255);
    p.setFilterBitmap(false);
    c.drawBitmap(sky, null, box, p);
    int s = Math.min(Math.round(d * size), Math.round(getHeight() * .86f));
    actor.draw(c, (getWidth() - s) / 2, Math.round(getHeight() * .89f - s * 94 / 96f), s, false);
    removeCallbacks(next);
    if (active) postDelayed(next, Math.max(15, actor.due - t));
  }
}
