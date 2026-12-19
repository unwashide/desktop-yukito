package dev.unwashide.yukino;

import java.util.Random;

// A shuffled set keeps the less frequent clips visible, even in a short session.
final class Frequent {
  static final String LAP = "lap", WALK = "walk";
  private final Random random;
  private final String[] actions = {
    "openBook", "tea", "hair", "arms", "openBook", "smile", "bend", "left"
  };
  private int next, group, remaining;
  private String last = "";
  private boolean lapNext, movementDue;

  Frequent(Random random) {
    this.random = random;
    reset();
  }

  void reset() {
    group = 0;
    movementDue = false;
    remaining = 0;
    lapNext = random.nextBoolean();
    last = "";
  }

  private void shuffle() {
    int base = 4 * group;
    if (group == 1) {
      for (int i = base; i < base + 4; i++)
        if (actions[i].equals("left") || actions[i].equals("right"))
          actions[i] = random.nextBoolean() ? "left" : "right";
    }
    for (int i = base + 3; i > base; i--) swap(i, base + random.nextInt(i - base + 1));
    if (actions[base].equals(last)) swap(base, base + 1 + random.nextInt(3));
    next = base;
    remaining = 4;
    group = 1 - group;
  }

  private void swap(int i, int j) {
    String temp = actions[i];
    actions[i] = actions[j];
    actions[j] = temp;
  }

  String choose(boolean canWalk, boolean canLap) {
    if (movementDue) {
      movementDue = false;
      if (canWalk) {
        boolean lap = lapNext && canLap;
        lapNext = !lapNext;
        return lap ? LAP : WALK;
      }
    }
    if (remaining == 0) shuffle();
    last = actions[next++];
    movementDue = --remaining == 0;
    return last;
  }

  int pause() {
    return 5000 + random.nextInt(5001);
  }

  int reading() {
    return 13000 + random.nextInt(6001);
  }

  int sleep() {
    return 12000 + random.nextInt(6001);
  }
}
