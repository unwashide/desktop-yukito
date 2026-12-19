package dev.unwashide.yukino;

import static dev.unwashide.yukino.Motion.*;

import java.util.Random;

public class MotionTest {
  static void require(boolean ok, String message) {
    if (!ok) throw new AssertionError(message);
  }

  static void settle(Motion p, float target) {
    for (int frame = 0; frame < 300; frame++) {
      boolean done = p.move(frame % 3 == 0 ? .045f : .016f);
      require(p.x >= p.left && p.x <= p.right && p.y >= p.top && p.y <= p.floor, "off screen");
      if (done || p.mode == STILL) {
        require(p.y == target && p.mode == STILL, "wrong surface " + p.y + " vs " + target);
        return;
      }
    }
    throw new AssertionError("no landing");
  }

  public static void main(String[] args) {
    Random r = new Random(42);
    for (int i = 0; i < 5000; i++) {
      Motion p = new Motion();
      float d = 1 + r.nextFloat() * 3f;
      float size = d * (48 + r.nextInt(81));
      int height = (i % 2 == 0 ? 2712 : 1220);
      int width = (i % 2 == 0 ? 1220 : 2712);
      float floor = height - 55,
          edge = Math.max(size + 100, height * (.36f + .42f * r.nextFloat()));
      p.bounds(size / 2, width - size / 2, 100 + size, floor, d);
      require(p.y == floor, "initial");
      p.keyboard(true, edge);
      require(p.mode == UP, "open IME");
      for (int k = 0; k < i % 12; k++) p.move(.016f);
      p.resizeShelf(edge + 40);
      settle(p, edge + 40);
      p.resizeShelf(edge);
      require(p.y == edge, "height changed");
      p.keyboard(false, 0);
      for (int k = 0; k < i % 13; k++) p.move(.02f);
      p.keyboard(true, edge);
      settle(p, edge);
      p.keyboard(false, 0);
      settle(p, floor);
      p.walk(-500, 1100);
      settle(p, floor);
      require(p.x == p.left, "walk");
      p.hold(-50, -50);
      p.release(230, -100);
      settle(p, floor);
      p.gravity = false;
      p.hold(700, 0.65f * height);
      p.release(30, 90);
      float home = p.y;
      require(p.mode == STILL, "floating");
      p.keyboard(true, edge);
      settle(p, edge);
      p.keyboard(false, 0);
      settle(p, home);
    }
    System.out.println("OK: 5000 portrait/landscape scenarios");
  }
}
