package dev.unwashide.yukino;

import static dev.unwashide.yukino.Motion.*;

import java.util.Random;

public final class EdgeTest {
  static void check(boolean b, String detail) {
    if (!b) throw new AssertionError(detail);
  }

  static void lap(Random r, int w, int h, int size, boolean clockwise, int seconds, int i) {
    Motion m = new Motion();
    EdgeWalk path = new EdgeWalk();
    float l = 16, top = 80, right = w - 40, bottom = h - 84;
    m.bounds(l + size * .5f, right - size * .5f, top + size, bottom, 3);
    m.x =
        i % 4 == 0
            ? m.left
            : i % 4 == 1
                ? m.right
                : i % 4 == 2
                    ? (m.left + m.right) * .5f
                    : m.left + r.nextFloat() * (m.right - m.left);
    check(path.begin(m, size, clockwise, r.nextFloat(), seconds), "refused");
    if (i % 4 == 2) check(path.forward != clockwise, "direction");
    check(Math.abs(path.duration() - seconds) < .01, "duration");
    m.mode = PERIMETER;
    float dt = .016f, elapsed = 0;
    int edges = 0, transitions = 0;
    String[] sequence = {"walk", "crouch", "jump", "fall", "land"};
    int[][] times = {
      {88, 88, 88, 88, 88, 88, 88, 88, 88, 88, 88, 88},
      {75, 90},
      {90, 90, 90, 90},
      {120, 120, 120, 120},
      {60, 85, 70, 80, 90}
    };
    float crouchAt = 0, airAt = 0, landAt = 0;

    while (m.mode == PERIMETER) {
      float x = m.x, y = m.y, old = path.rotation;
      dt = .012f + r.nextFloat() * .036f;
      boolean finished = path.advance(m, dt);
      elapsed += dt;
      check(elapsed < seconds + .1f, "timeout");
      check(finished == (m.mode == STILL), "incorrect state");
      boolean airborne = path.clip().equals("jump") || path.clip().equals("fall");
      double speed =
          airborne || transitions % 5 == 3 ? size * 3.6 : (2.0 * (h + w) + w) / (seconds - 4);
      check(Math.hypot(x - m.x, y - m.y) < dt * speed + 1, "discontinuity");
      if (!path.clip().equals(sequence[transitions % 5])) {
        transitions++;
        check(sequence[transitions % 5].equals(path.clip()), "unexpected phase " + path.clip());
        if (path.clip().equals("crouch")) crouchAt = elapsed;
        if (path.clip().equals("jump")) {
          airAt = elapsed;
          check(Math.abs(airAt - crouchAt - .165) < .05, "coil length");
        }
        if (path.clip().equals("land")) {
          landAt = elapsed;
          check(Math.abs(landAt - airAt - .45) < .05, "air length");
        }
        if (path.clip().equals("walk"))
          check(Math.abs(elapsed - landAt - .385) < .05, "landing length");
      } else if (path.clip().equals("crouch") || path.clip().equals("land")) {
        check(x == m.x && y == m.y && path.rotation == old, "sliding while grounded");
      }
      int[] frames = times[transitions % 5];
      check(path.pose(frames) >= 0 && path.pose(frames) < frames.length, "pose");
      if (airborne) {
        float cy = m.y - size * 46f / 96;
        check(m.x > l && m.x < right && cy > top && cy < bottom, "outside");
      }
      float diff = Math.abs(path.rotation - old);
      check(Math.min(diff, 360 - diff) < 18, "turn jump");

      if (!path.corner()) {
        float normal = size * 46f / 96, cy = m.y - normal;
        int deg = ((int) path.rotation + 360) % 360;
        check(deg % 90 == 0, "straight");
        edges |= 1 << (deg / 90);
        if (deg == 0) check(Math.abs(m.y - bottom) < .01, "bottom");
        if (deg == 90) check(Math.abs(m.x - normal - l) < .01, "left");
        if (deg == 180) check(Math.abs(cy - normal - top) < .01, "top");
        if (deg == 270) check(Math.abs(m.x + normal - right) < .01, "right");
      }
    }
    check(transitions == 20, "not four complete jumps");
    check(edges == 15 && path.rotation == 0 && m.y == bottom, "incomplete");
    check(Math.abs(seconds - elapsed) <= dt + .01f, "elapsed");
  }

  public static void main(String[] args) {
    Random r = new Random(772);
    for (int i = 0; i < 1000; i++) {
      int w = i % 2 == 0 ? 1220 : 2712, h = i % 2 == 0 ? 2712 : 1220;
      int size = 144 + r.nextInt(241), s = 35 + r.nextInt(31);
      lap(r, w, h, size, false, s, i);
      lap(r, w, h, size, true, s, i);
    }
    System.out.println("OK: 2000 laps, both directions and orientations");
  }
}
