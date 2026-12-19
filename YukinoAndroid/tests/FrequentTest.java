package dev.unwashide.yukino;

import java.util.*;

public final class FrequentTest {
  static void check(boolean ok, String msg) {
    if (!ok) throw new AssertionError(msg);
  }

  static void range(int n, int a, int b) {
    check(a <= n && n <= b, "bad timer: " + n);
  }

  public static void main(String[] args) {
    Frequent f = new Frequent(new Random(931));
    int laps = 0, walks = 0, books = 0;
    String previous = "";
    for (int i = 0; i < 2000; i++) {
      Set<String> group = new HashSet<>();
      for (int j = 0; j < 4; j++) {
        String name = f.choose(true, true);
        check(!previous.equals(name), "repeat");
        check(!name.equals("lap") && !name.equals("walk"), "too early");
        check(group.add(name), "duplicate");
        if (name.equals("openBook")) books++;
        previous = name;
        range(f.pause(), 5000, 10000);
        range(f.reading(), 13000, 19000);
        range(f.sleep(), 12000, 18000);
      }
      check(group.contains("openBook"), "missing book");
      String action = f.choose(true, true);
      if (action.equals("lap")) laps++;
      if (action.equals("walk")) walks++;
    }
    check(laps == 1000 && walks == 1000 && books == 2000, "mix");
    for (int i = 0; i < 100; i++) {
      String name = f.choose(false, true);
      check(!name.equals("walk") && !name.equals("lap"), "walked midair");
    }
    for (int i = 0; i < 100; i++) check(!f.choose(true, false).equals("lap"), "edges disabled");
    System.out.println(
        "OK: 10000 choices, 8000 stationary, 2000 books, 1000 laps, 1000 short walks");
  }
}
