package dev.unwashide.yukino;

import static android.view.WindowManager.LayoutParams.*;
import static dev.unwashide.yukino.Motion.*;

import android.content.*;
import android.graphics.*;
import android.hardware.input.InputManager;
import android.os.*;
import android.view.*;
import java.util.Random;
import java.util.function.Consumer;

final class PetOverlay extends View implements SharedPreferences.OnSharedPreferenceChangeListener {
  private static final int FLAGS =
      FLAG_NOT_FOCUSABLE | FLAG_NOT_TOUCH_MODAL | FLAG_LAYOUT_IN_SCREEN | FLAG_LAYOUT_NO_LIMITS;
  private final WindowManager wm;
  private final WindowManager.LayoutParams params =
      new WindowManager.LayoutParams(
          1, 1, TYPE_APPLICATION_OVERLAY, FLAGS, PixelFormat.TRANSLUCENT);
  private final Motion m = new Motion();
  private final Atlas.Player actor;
  private final EdgeWalk route = new EdgeWalk();
  private boolean edges, preparing, firstLap = true;
  private int missedLaps;
  private float angle, unwindFrom;
  private long unwindAt;
  private final Paint keyPaint = new Paint();
  private final Runnable longPress = this::startManualLap;
  private final SharedPreferences prefs;
  private final Consumer<RuntimeException> error;
  private final Handler h = new Handler(Looper.getMainLooper());
  private final Random rand = new Random();
  private final Frequent frequent = new Frequent(rand);
  private final String[] gestures = {
    "tea", "arms", "hair", "smile", "left", "right", "openBook", "bend"
  };
  private final String[] phrases = {
    "Ты снова отвлёкся.\nЯ тут ни при чём.",
    "Чай остынет раньше,\nчем ты закончишь.",
    "Это был план?\nКакая смелая гипотеза.",
    "Ещё одна вкладка.\nРазумеется.",
    "Я дочитаю главу.\nНе спеши.",
    "Пять минут тишины.\nРедкая роскошь."
  };
  private final Paint bubble = new Paint(Paint.ANTI_ALIAS_FLAG);
  private final RectF box = new RectF();
  private final int slop;
  private float d, opacity = .78f;
  private int size, level, screenW, screenH, imeHeight, drawX, drawY;
  private boolean attached, active, pass, faceRight, pressed, fast, chatty, follow;
  private long last, actionAt, blinkAt, responseAt, restUntil, speakAt, hideAt;
  private long anchorStart;
  private float anchor = 94, fromAnchor = 94;
  private float startX, startY, ox, oy;
  private VelocityTracker velocity;
  private String[] saying;
  private final Runnable frame = this::tick;
  private final Runnable check = this::measureScreen;

  PetOverlay(Context c, SharedPreferences prefs, Consumer<RuntimeException> error) {
    super(c);
    this.prefs = prefs;
    this.error = error;
    wm = c.getSystemService(WindowManager.class);
    actor = new Atlas.Player(c);
    slop = ViewConfiguration.get(c).getScaledTouchSlop();
    if (Build.VERSION.SDK_INT >= 31)
      opacity =
          Math.min(
              opacity,
              c.getSystemService(InputManager.class).getMaximumObscuringOpacityForTouch() - .015f);
    params.gravity = Gravity.TOP | Gravity.LEFT;
    params.setFitInsetsTypes(0);
    params.layoutInDisplayCutoutMode = LAYOUT_IN_DISPLAY_CUTOUT_MODE_ALWAYS;
    params.softInputMode = SOFT_INPUT_ADJUST_NOTHING;
    params.setTitle("Yukino");
    setContentDescription("Юкино");
    setOnApplyWindowInsetsListener(
        (v, insets) -> {
          recheck();
          return insets;
        });
  }

  void attach() {
    wm.addView(this, params);
    attached = true;
    prefs.registerOnSharedPreferenceChangeListener(this);
    long t = SystemClock.uptimeMillis();
    responseAt = t - 5000;
    speakAt = t + 540000;
    settings(t);
    inviteLap(t);
    play("idle", t);
    visible(true);
  }

  void detach() {
    h.removeCallbacksAndMessages(null);
    prefs.unregisterOnSharedPreferenceChangeListener(this);
    releaseTracker();
    active = false;
    if (attached) {
      attached = false;
      try {
        wm.removeViewImmediate(this);
      } catch (IllegalArgumentException ignored) {
      }
    }
  }

  void visible(boolean show) {
    if (!attached) return;
    active = show;
    h.removeCallbacksAndMessages(null);
    if (!show) {
      if (m.mode == DRAG) {
        m.release(0, 0);
        play(m.gravity ? "fall" : "idle", SystemClock.uptimeMillis());
      }
      pressed = false;
      releaseTracker();
      setVisibility(INVISIBLE);
    } else {
      last = SystemClock.uptimeMillis();
      measureScreen();
      wake();
      setVisibility(VISIBLE);
    }
  }

  private void settings(long t) {
    int requested = prefs.getInt("activity", 1);
    if (level != requested) frequent.reset();
    level = requested;
    edges = prefs.getBoolean("edges", true);
    if (!edges || level == 0) leaveRoute(t, true);
    follow = prefs.getBoolean("ime", true);
    boolean old = m.gravity;
    m.gravity = prefs.getBoolean("gravity", true);
    if (old != m.gravity && m.ready && !m.keyboard && m.mode != DRAG) {
      leaveRoute(t, false);
      if (m.gravity) {
        m.release(0, 0);
        play("fall", t);
      } else {
        m.mode = STILL;
        m.home = m.y;
        play("idle", t);
      }
    }
    pass = prefs.getBoolean("pass", false);
    if (pass && pressed) {
      pressed = false;
      releaseTracker();
      if (m.mode == DRAG) {
        m.release(0, 0);
        play(m.gravity ? "fall" : "idle", t);
      }
    }
    chatty = prefs.getBoolean("speech", false);
    if (!chatty) saying = null;
    schedule(t);
  }

  @Override
  public void onSharedPreferenceChanged(SharedPreferences p, String key) {
    long t = SystemClock.uptimeMillis();
    settings(t);
    if (key.equals("edges") || key.equals("activity")) firstLap = true;
    inviteLap(t);
    recheck();
    wake();
  }

  void recheck() {
    if (active) {
      h.removeCallbacks(check);
      h.post(check);
    }
  }

  private void wake() {
    if (active) {
      h.removeCallbacks(frame);
      h.post(frame);
    }
  }

  // WindowMetrics gives display-relative IME insets even when this tiny window
  // doesn't intersect the keyboard. No input connection, text or accessibility events.
  private void measureScreen() {
    if (!active) return;
    h.removeCallbacks(check);
    try {
      WindowMetrics metrics = wm.getCurrentWindowMetrics();
      Rect bounds = metrics.getBounds();
      WindowInsets in = metrics.getWindowInsets();
      Insets bars =
          in.getInsetsIgnoringVisibility(
              WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
      d = getResources().getDisplayMetrics().density;
      int w = bounds.width(), height = bounds.height();
      int bottom = height - bars.bottom;
      int keyboard = in.getInsets(WindowInsets.Type.ime()).bottom;
      if (keyboard < bars.bottom + 32 * d || keyboard >= height - bars.top) keyboard = 0;
      boolean on = keyboard > 0 && follow;
      int edge = height - keyboard;
      int s =
          Math.max(
              1,
              Math.min(
                  Math.round(d * prefs.getInt("size", 88)),
                  Math.min(w - bars.left - bars.right, (on ? edge : bottom) - bars.top)));
      boolean changed =
          screenW != w
              || screenH != height
              || size != s
              || imeHeight != keyboard
              || on != m.keyboard
              || m.floor != bottom
              || m.left != bars.left + s / 2f
              || m.right != w - bars.right - s / 2f
              || m.top != bars.top + s;
      if (changed) {
        long t = SystemClock.uptimeMillis();
        boolean fromRoute = leaveRoute(t, !on);
        if (m.ready && w != screenW && screenW > 0) m.x = m.x * w / screenW;
        size = s;
        screenW = w;
        screenH = height;
        imeHeight = keyboard;
        m.bounds(bars.left + s / 2f, w - bars.right - s / 2f, bars.top + s, bottom, d);
        if (on != m.keyboard) {
          pressed = false;
          releaseTracker();
          faceRight = false;
          saying = null;
          restUntil = 0;
          h.removeCallbacks(longPress);
          m.keyboard(on, edge);
          if (on && fromRoute) m.home = m.floor;
          play(m.mode == UP ? "jump" : "fall", t);
          last = t;
        } else if (on) m.resizeShelf(edge);
        else if (keyboard > 0 && pressed) {
          pressed = false;
          releaseTracker();
          if (m.mode == DRAG) {
            m.release(0, 0);
            play(m.gravity ? "fall" : "idle", t);
          }
        }
        if (keyboard > 0) saying = null;
        wake();
      }
      h.postDelayed(check, keyboard > 0 ? 150 : 200);
    } catch (RuntimeException e) {
      fail(e);
    }
  }

  private void fail(RuntimeException e) {
    active = false;
    h.removeCallbacksAndMessages(null);
    error.accept(e);
  }

  private void schedule(long now) {
    actionAt =
        now
            + (long)
                (level == 2
                    ? frequent.pause()
                    : (level == 0 ? 92000 : 47000) * (.7 + rand.nextDouble() * .9));
    blinkAt = now + 3000 + rand.nextInt(4400);
  }

  private void play(String name, long t) {
    actor.play(name, t);
    if (actor.clip.anchor != anchor) {
      fromAnchor = anchor;
      anchorStart = t;
    } else anchorStart = 0;
  }

  private void inviteLap(long t) {
    if (firstLap && edges && level == 1) actionAt = t + 10000 + rand.nextInt(5001);
  }

  private boolean startLap(long t) {
    if (!edges
        || level == 0
        || imeHeight > 0
        || preparing
        || saying != null
        || !route.begin(
            m, size, rand.nextBoolean(), .12f + .76f * rand.nextFloat(), 35 + rand.nextInt(31)))
      return false;
    restUntil = 0;
    missedLaps = 0;
    firstLap = false;
    fast = false;
    preparing = true;
    faceRight = route.forward;
    play("turn", t);
    return true;
  }

  private void startManualLap() {
    if (active && pressed && startLap(SystemClock.uptimeMillis())) {
      if (level == 2) frequent.reset();
      pressed = false;
      releaseTracker();
      performHapticFeedback(HapticFeedbackConstants.LONG_PRESS);
      wake();
    }
  }

  // A new surface or a gesture takes priority over the path. Return upright
  // along the shorter arc instead of snapping through a half turn.
  private boolean leaveRoute(long t, boolean drop) {
    if (!preparing && m.mode != PERIMETER) return false;
    preparing = false;
    unwindFrom = angle % 360;
    if (unwindFrom > 180) unwindFrom -= 360;
    if (unwindFrom < -180) unwindFrom += 360;
    unwindAt = unwindFrom == 0 ? 0 : t;
    m.mode = STILL;
    faceRight = false;
    last = t;
    if (drop) {
      m.home = m.floor;
      if (m.y < m.floor - 1) {
        m.vx = m.vy = 0;
        m.mode = DOWN;
        play("fall", t);
      } else {
        m.y = m.floor;
        play("idle", t);
        schedule(t);
      }
    }
    return true;
  }

  private void decide(long t) {
    schedule(t);
    if (chatty && t >= speakAt && imeHeight == 0 && m.y > size + 70 * d) {
      saying = phrases[rand.nextInt(phrases.length)].split("\n");
      hideAt = t + 4800;
      speakAt = t + 540000;
      return;
    }
    boolean grounded = Math.abs(m.y - m.floor) < 1;
    if (level == 2) {
      String choice = frequent.choose(grounded && imeHeight == 0, edges);
      if (choice.equals(Frequent.LAP) && startLap(t)) return;
      if (!choice.equals(Frequent.LAP) && !choice.equals(Frequent.WALK)) {
        play(choice, t);
        return;
      }
    } else if (edges && level > 0 && imeHeight == 0 && grounded) {
      if ((firstLap || missedLaps >= 2 || rand.nextFloat() < .42f) && startLap(t)) return;
      missedLaps++;
    }
    if (level > 0 && (level == 2 || rand.nextFloat() > .45f) && grounded) {
      float delta = (65 + rand.nextInt(126)) * size / 96f * (rand.nextBoolean() ? -1 : 1);
      m.goal = clamp(m.x + delta, m.left, m.right);
      if (Math.abs(m.x - m.goal) < size * .4f) m.goal = clamp(m.x - delta, m.left, m.right);
      if (Math.abs(m.x - m.goal) > size * .3f) {
        fast = rand.nextFloat() < (level == 2 ? .25f : .05f);
        faceRight = m.goal > m.x;
        play("turn", t);
        return;
      }
    }
    play(gestures[rand.nextInt(gestures.length)], t);
  }

  private void finish(long t) {
    switch (actor.state) {
      case "turn":
        if (preparing) {
          preparing = false;
          m.mode = PERIMETER;
          last = t;
          play("walk", t);
          break;
        }
        m.walk(m.goal, (fast ? 5 / .054f : 3 / .088f) * size / 96f);
        play(fast ? "run" : "walk", t);
        break;
      case "jump":
        if (m.mode == DOWN) play("fall", t);
        break;
      case "land":
        if (m.keyboard) {
          play("bend", t);
          break;
        }
        faceRight = false;
        play("idle", t);
        schedule(t);
        break;
      case "bend":
        play(m.keyboard ? "sit" : "sleep", t);
        if (!m.keyboard) restUntil = t + (level == 2 ? frequent.sleep() : 38000);
        break;
      case "openBook":
        play("read", t);
        restUntil = t + (level == 2 ? frequent.reading() : 25000);
        break;
      case "blink":
        play("idle", t);
        break;
      default:
        faceRight = false;
        play("idle", t);
        schedule(t);
    }
  }

  private void tick() {
    if (!active || !m.ready) return;
    long t = SystemClock.uptimeMillis();
    float dt = clamp((t - last) / 1000f, 0, .05f);
    last = t;
    if (saying != null && t >= hideAt) saying = null;
    if (m.mode == PERIMETER) {
      if (!pressed) {
        boolean done = route.advance(m, dt);
        angle = route.rotation;
        if (done) play("stop", t);
        else {
          if (!actor.state.equals(route.clip())) play(route.clip(), t);
          actor.index = route.pose(actor.clip.times);
        }
      }
    } else if (!pressed && m.move(dt)) {
      play(actor.state.equals("walk") || actor.state.equals("run") ? "stop" : "land", t);
    } else if (m.mode == DOWN && actor.state.equals("jump")) play("fall", t);
    if (m.mode != PERIMETER && actor.finished(t)) finish(t);
    if (unwindAt != 0) {
      float k = clamp((t - unwindAt) / 240f, 0, 1);
      angle = unwindFrom * (1 - k) * (1 - k);
      if (k >= 1 || (m.keyboard && m.mode == STILL)) {
        angle = 0;
        unwindAt = 0;
      }
    }
    if (!m.keyboard && !pressed && m.mode == STILL) {
      if (restUntil > 0 && t >= restUntil) {
        restUntil = 0;
        play(actor.state.equals("read") ? "closeBook" : "stand", t);
      } else if (actor.state.equals("idle")) {
        if (t >= actionAt) decide(t);
        else if (t >= blinkAt && actor.index == 0) {
          play("blink", t);
          blinkAt = t + 3000 + rand.nextInt(4400);
        }
      }
    }
    if (anchorStart > 0) {
      float k = clamp((t - anchorStart) / 185f, 0, 1);
      anchor = actor.clip.anchor + (fromAnchor - actor.clip.anchor) * (1 - k) * (1 - k) * (1 - k);
      if (k >= 1) anchorStart = 0;
    }
    render();
    long delay = Math.max(16, Math.min(2500, actor.due - t));
    if (m.mode == UP
        || m.mode == DOWN
        || m.mode == WALK
        || m.mode == PERIMETER
        || unwindAt != 0
        || anchorStart > 0) delay = 16;
    if (level == 2 && !m.keyboard && !pressed && m.mode == STILL) {
      if (restUntil > t) delay = Math.min(delay, restUntil - t);
      else if (actor.state.equals("idle") && actionAt > t) delay = Math.min(delay, actionAt - t);
    }
    if (saying != null) delay = Math.min(delay, Math.max(16, hideAt - t));
    if (active) h.postDelayed(frame, delay);
  }

  private void render() {
    // On Android 12+ a fully opaque overlay can block keys even with
    // FLAG_NOT_TOUCHABLE. Keep the entire seated window above the keyboard.
    boolean perched = m.keyboard && m.mode == STILL;
    boolean through = pass || imeHeight > 0 || saying != null;
    int width = saying == null ? Math.round(size * .72f) : Math.min(screenW, Math.round(194 * d));
    int rise = saying == null ? 0 : Math.round(56 * d);
    int height = size + rise;
    int x = Math.round(clamp(m.x - width * .5f, 0, screenW - width));
    int y = Math.round(m.y - size * anchor / 96f) - rise;
    if (perched) {
      height = Math.round(size * Math.max(91, anchor) / 96f);
      y = Math.round(m.shelf) - height;
    }
    boolean rotated = angle != 0 || m.mode == PERIMETER;
    if (rotated) {
      boolean corner = unwindAt != 0 || route.corner();
      boolean side = Math.abs(angle) == 90 || Math.abs(angle) == 270;
      int thin = Math.round(size * .76f);
      width = corner ? (int) Math.ceil(size * 1.25f) : side ? size : thin;
      height = corner ? width : side ? thin : size;
      x = Math.round(m.x - width / 2f);
      y = Math.round(m.y - size * 46f / 96f - height / 2f);
    }
    float alpha = perched ? 1f : through ? opacity : 1f;
    int flags = FLAGS | (through ? FLAG_NOT_TOUCHABLE : 0);
    drawX = Math.round(m.x - size / 2f) - x;
    drawY = rotated ? Math.round((height - size) / 2f) : rise;
    if (x != params.x
        || y != params.y
        || width != params.width
        || height != params.height
        || flags != params.flags
        || alpha != params.alpha) {
      params.x = x;
      params.y = y;
      params.width = width;
      params.height = height;
      params.flags = flags;
      params.alpha = alpha;
      try {
        wm.updateViewLayout(this, params);
      } catch (RuntimeException e) {
        fail(e);
        return;
      }
    }
    invalidate();
  }

  // A little raised key under the sitting pose keeps her legs visible
  // without covering the suggestion strip. Coordinates match the 96px tiles.
  private void key(Canvas c, int color, float l, float t, float r, float b) {
    keyPaint.setColor(color);
    c.drawRect(l, t, r, b, keyPaint);
  }

  @Override
  protected void onDraw(Canvas c) {
    if (m.keyboard && actor.state.equals("sit")) {
      c.save();
      c.translate(drawX, 0);
      c.scale(size / 96f, size / 96f);
      key(c, 0xff211d36, 26, 69, 70, 91);
      key(c, 0xff211d36, 24, 71, 72, 89);
      key(c, 0xff726298, 26, 72, 70, 89);
      key(c, 0xffa895da, 26, 70, 70, 85);
      key(c, 0xffded0ff, 28, 69, 68, 72);
      key(c, 0xffc5b1ed, 27, 72, 69, 83);
      c.restore();
    }
    c.save();
    if (angle != 0) c.rotate(angle, drawX + size / 2f, drawY + size / 2f);
    actor.draw(c, drawX, drawY, size, faceRight);
    c.restore();
    if (saying != null) {
      bubble.setColor(0xfff1eefe);
      box.set(0, 0, getWidth(), 50 * d);
      c.drawRoundRect(box, 12 * d, 12 * d, bubble);
      bubble.setTextSize(13 * d);
      bubble.setColor(0xff222037);
      bubble.setTextAlign(Paint.Align.CENTER);
      for (int i = 0; i < saying.length; i++)
        c.drawText(saying[i], getWidth() / 2f, (20 + i * 17) * d, bubble);
    }
  }

  private void releaseTracker() {
    if (velocity != null) {
      velocity.recycle();
      velocity = null;
    }
  }

  @Override
  public boolean onTouchEvent(MotionEvent event) {
    if (imeHeight > 0 || pass) return false;
    int a = event.getActionMasked();
    long t = SystemClock.uptimeMillis();
    float x = event.getRawX(), y = event.getRawY();
    if (a == MotionEvent.ACTION_DOWN) {
      pressed = true;
      if (edges && level > 0 && m.mode == STILL && !preparing && Math.abs(m.y - m.floor) < 1)
        h.postDelayed(longPress, 550);
      startX = x;
      startY = y;
      ox = x - m.x;
      oy = y - m.y;
      releaseTracker();
      velocity = VelocityTracker.obtain();
    }
    if (a == MotionEvent.ACTION_UP || a == MotionEvent.ACTION_CANCEL) h.removeCallbacks(longPress);
    if (!pressed) return false;
    MotionEvent raw = MotionEvent.obtain(event);
    raw.offsetLocation(x - event.getX(), y - event.getY());
    velocity.addMovement(raw);
    raw.recycle();
    if (a == MotionEvent.ACTION_MOVE
        && (m.mode == DRAG || Math.hypot(x - startX, y - startY) > slop)) {
      if (m.mode != DRAG) {
        h.removeCallbacks(longPress);
        leaveRoute(t, false);
        faceRight = false;
        restUntil = 0;
        play("drag", t);
      }
      m.hold(x - ox, y - oy);
    }
    if (a == MotionEvent.ACTION_CANCEL || a == MotionEvent.ACTION_UP) {
      pressed = false;
      restUntil = 0;
      faceRight = false;
      if (m.mode == DRAG) {
        velocity.computeCurrentVelocity(1000, 1200 * d);
        m.release(velocity.getXVelocity() * .24f, velocity.getYVelocity() * .18f);
        play(m.gravity ? (m.mode == UP ? "jump" : "fall") : "idle", t);
        schedule(t);
      } else if (leaveRoute(t, true)) {
        if (m.mode == STILL && a == MotionEvent.ACTION_UP) performClick();
      } else if (m.mode == UP || m.mode == DOWN) {
        m.release(0, 0);
        play(m.gravity ? "fall" : "idle", t);
        schedule(t);
      } else {
        m.mode = STILL;
        if (a == MotionEvent.ACTION_UP) performClick();
        else {
          play("idle", t);
          schedule(t);
        }
      }
      releaseTracker();
      last = t;
    }
    wake();
    return true;
  }

  @Override
  public boolean performClick() {
    super.performClick();
    long t = SystemClock.uptimeMillis();
    play(t - responseAt < 1800 ? "annoyed" : "smile", t);
    responseAt = t;
    wake();
    return true;
  }
}
