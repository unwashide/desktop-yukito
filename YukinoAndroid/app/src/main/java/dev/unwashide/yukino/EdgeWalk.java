package dev.unwashide.yukino;

// The sprite's centre stays a fixed foot-to-centre distance from each straight wall.
// Each corner takes one second, independent of screen size and walking speed.
final class EdgeWalk {
  static final float CROUCH = .165f, AIR = .450f, LAND = .385f;
  static final float CORNER = CROUCH + AIR + LAND;
  private float left, bottom, right, top, gap, contact;
  private float rate, seconds, elapsed, walked;
  private final float[] lengths = new float[5];
  private int pixels;
  private String clip = "walk";
  private float progress;
  float rotation;
  boolean forward;

  boolean begin(Motion m, int size, boolean clockwiseOnScreen, float endFraction, float seconds) {
    if (!m.ready || m.keyboard || m.mode != Motion.STILL || Math.abs(m.y - m.floor) > 1)
      return false;
    pixels = size;
    contact = size * 46f / 96;
    left = m.left - size * .5f + contact;
    right = m.right + size * .5f - contact;
    bottom = m.floor - contact;
    top = m.top - size + contact;
    float w = right - left, h = bottom - top;
    gap = Math.min(size * .70f, Math.min(w, h) * .30f);
    if (gap < size * .23f) return false;
    forward = !clockwiseOnScreen;
    if (m.x < left + gap) forward = true;
    if (m.x > right - gap) forward = false;
    float start = forward ? m.x : left + right - m.x;
    lengths[0] = right - gap - start;
    lengths[1] = lengths[3] = h - 2 * gap;
    lengths[2] = w - 2 * gap;
    lengths[4] = lengths[2] * Motion.clamp(endFraction, .12f, .88f);
    this.seconds = Motion.clamp(seconds, 30, 90);
    float distance = 0;
    for (float length : lengths) distance += length;
    rate = distance / (this.seconds - 4 * CORNER);
    rotation = elapsed = progress = walked = 0;
    clip = "walk";
    return true;
  }

  String clip() {
    return clip;
  }

  boolean corner() {
    return !"walk".equals(clip);
  }

  float duration() {
    return seconds;
  }

  // Synchronise the atlas frames to distance on foot and to the jump phase in air.
  int pose(int[] times) {
    if (!corner()) return (int) (walked * 32f / pixels) % times.length;
    int duration = 0;
    for (int time : times) duration += time;
    float at = progress * duration;
    for (int i = 0; i < times.length - 1; i++) {
      at -= times[i];
      if (at < 0) return i;
    }
    return times.length - 1;
  }

  // u is distance back from the corner on the old edge, v is distance up the new edge.
  private void place(Motion m, int side, float u, float v, float turn) {
    float cx, cy;
    switch (side) {
      case 1:
        cx = right - v;
        cy = top + u;
        break;
      case 2:
        cx = left + u;
        cy = top + v;
        break;
      case 3:
        cx = left + v;
        cy = bottom - u;
        break;
      default:
        cx = right - u;
        cy = bottom - v;
    }
    m.x = forward ? cx : left + right - cx;
    m.y = cy + contact;
    float degrees = 90f * (side + turn);
    rotation = degrees >= 360 ? 0 : forward ? -degrees : degrees;
  }

  private void hop(Motion m, int side, float t) {
    if (t < CROUCH) {
      clip = "crouch";
      progress = t / CROUCH;
      place(m, side, gap, 0, 0);
    } else if (t < CROUCH + AIR) {
      float p = (t - CROUCH) / AIR;
      clip = p < .55f ? "jump" : "fall";
      progress = p < .55f ? p / .55f : (p - .55f) / .45f;
      // A parabolic hop away from the corner. The feet leave the old surface
      // before rotation begins and align with the next one before impact.
      float lift = gap * .29f * 4 * p * (1 - p);
      float turn = Motion.clamp((p - .07f) / .86f, 0, 1);
      turn = turn * turn * (3 - 2 * turn);
      place(m, side, gap * (1 - p) + lift, gap * p + lift, turn);
    } else {
      clip = "land";
      progress = (t - CROUCH - AIR) / LAND;
      place(m, side, 0, gap, 1);
    }
  }

  boolean advance(Motion m, float dt) {
    elapsed = Math.min(seconds, elapsed + dt);
    float t = elapsed;
    walked = 0;
    for (int side = 0; side < 5; side++) {
      float leg = lengths[side] / rate;
      if (t < leg || side == 4) {
        float step = elapsed >= seconds ? lengths[side] : Math.min(t * rate, lengths[side]);
        walked += step;
        clip = "walk";
        float remaining = (side == 4 ? lengths[2] : lengths[side]) - step;
        place(m, side, gap + remaining, 0, 0);
        if (elapsed < seconds) return false;
        m.y = m.floor;
        m.mode = Motion.STILL;
        return true;
      }
      walked += lengths[side];
      t -= leg;
      if (t < CORNER) {
        hop(m, side, t);
        return false;
      }
      t -= CORNER;
    }
    throw new AssertionError("Missing last leg");
  }
}
