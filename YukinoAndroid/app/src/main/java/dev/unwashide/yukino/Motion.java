package dev.unwashide.yukino;

// Coordinates in screen pixels. y denotes the contact point, not the sprite's top.
final class Motion {
  static final int STILL = 0, UP = 1, DOWN = 2, WALK = 3, DRAG = 4, PERIMETER = 5;
  float left, right, top, floor, shelf, x, y, vx, vy, g, goal;
  float home, step;
  boolean keyboard, gravity = true, ready;
  int mode;

  static float clamp(float x, float a, float b) {
    return Math.max(a, Math.min(b, x));
  }

  void bounds(float l, float r, float t, float b, float scale) {
    boolean grounded = ready && Math.abs(y - floor) < 1;
    left = l;
    right = Math.max(l, r);
    top = t;
    floor = Math.max(b, t);
    g = 2350 * scale;
    if (!ready) {
      x = right - 24 * scale;
      y = floor;
      home = y;
      ready = true;
    }
    if (grounded && !keyboard && mode == STILL) y = floor;
    x = clamp(x, left, right);
    y = clamp(y, top, floor);
    goal = clamp(goal, left, right);
    home = clamp(home, top, floor);
  }

  void keyboard(boolean on, float edge) {
    if (on && !keyboard) home = gravity ? floor : y;
    keyboard = on;
    shelf = clamp(edge, top, floor);
    if (!on && !gravity) shelf = home;
    vx = 0;
    float target = on ? shelf : gravity ? floor : home;
    if (target < y) {
      float apex = Math.max(top, target - g * .018f);
      vy = -(float) Math.sqrt(2 * g * (y - apex));
      mode = UP;
    } else {
      vy = 0;
      mode = DOWN;
    }
  }

  void resizeShelf(float edge) {
    shelf = clamp(edge, top, floor);
    if (mode == STILL) y = shelf;
    else if (y > shelf && mode == DOWN) keyboard(true, edge);
    else if (mode == UP)
      vy = -Math.max(Math.abs(vy), (float) Math.sqrt(2 * g * Math.max(0, y - shelf)));
  }

  void hold(float cx, float cy) {
    x = clamp(cx, left, right);
    y = clamp(cy, top, floor);
    mode = DRAG;
  }

  void release(float speedX, float speedY) {
    if (!gravity) {
      home = y;
      mode = STILL;
      return;
    }
    vx = speedX;
    vy = speedY;
    mode = vy < 0 ? UP : DOWN;
  }

  void walk(float dest, float speed) {
    goal = clamp(dest, left, right);
    step = speed;
    mode = WALK;
  }

  // Returns true only on arrival. Use exact constant-acceleration displacement.
  boolean move(float dt) {
    if (mode == WALK) {
      float dist = goal - x;
      x += clamp(dist, -step * dt, step * dt);
      if (Math.abs(dist) <= step * dt) {
        x = goal;
        mode = STILL;
        return true;
      }
    } else if (mode == UP || mode == DOWN) {
      float target = keyboard ? shelf : gravity ? floor : home;
      x = clamp(x + vx * dt, left, right);
      y += vy * dt + g * dt * dt * .5f;
      vy += g * dt;
      if (y <= top) {
        y = top;
        vy = Math.max(vy, 0);
      }
      if (vy >= 0) {
        mode = DOWN;
        if (y >= target) {
          y = target;
          mode = STILL;
          vx = vy = 0;
          return true;
        }
      }
    }
    return false;
  }
}
