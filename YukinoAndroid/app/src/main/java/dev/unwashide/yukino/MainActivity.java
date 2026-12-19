package dev.unwashide.yukino;

import android.Manifest;
import android.app.*;
import android.content.*;
import android.content.res.ColorStateList;
import android.graphics.*;
import android.graphics.drawable.*;
import android.net.Uri;
import android.os.*;
import android.provider.Settings;
import android.view.*;
import android.widget.*;

public final class MainActivity extends Activity {
  private static final int MAIN = 0xfff2eeff,
      MUTED = 0xffb5afc7,
      ACCENT = 0xffc7b3ff,
      INK = 0xff231938,
      PANEL = 0xff1c1b27;
  private SharedPreferences prefs;
  private float d;
  private TextView status, action;
  private Scene scene;
  private boolean waiting;
  private final TextView[] modes = new TextView[3];
  private final Handler ui = new Handler(Looper.getMainLooper());
  private final Runnable refresh =
      new Runnable() {
        public void run() {
          update();
          ui.postDelayed(this, 600);
        }
      };

  private int dp(float n) {
    return Math.round(d * n);
  }

  private GradientDrawable shape(int color, int radius) {
    GradientDrawable g = new GradientDrawable();
    g.setColor(color);
    g.setCornerRadius(dp(radius));
    return g;
  }

  private void ripple(View v, int color, int radius) {
    v.setBackground(
        new RippleDrawable(ColorStateList.valueOf(0x33ffffff), shape(color, radius), null));
  }

  private TextView text(String s, int sp, int color, boolean medium) {
    TextView t = new TextView(this);
    t.setText(s);
    t.setTextColor(color);
    t.setTextSize(sp);
    t.setGravity(Gravity.CENTER_VERTICAL);
    t.setTypeface(Typeface.create(medium ? "sans-serif-medium" : "sans-serif", Typeface.NORMAL));
    t.setIncludeFontPadding(false);
    return t;
  }

  private LinearLayout row(boolean vertical) {
    LinearLayout l = new LinearLayout(this);
    l.setOrientation(vertical ? LinearLayout.VERTICAL : LinearLayout.HORIZONTAL);
    l.setGravity(vertical ? Gravity.START : Gravity.CENTER_VERTICAL);
    return l;
  }

  private void add(LinearLayout parent, View child, int h, int margin) {
    LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, h < 0 ? h : dp(h));
    lp.topMargin = dp(margin);
    parent.addView(child, lp);
  }

  private void grow(LinearLayout parent, View child) {
    parent.addView(child, new LinearLayout.LayoutParams(0, -2, 1));
  }

  private LinearLayout panel(LinearLayout root, int gap) {
    LinearLayout p = row(true);
    p.setBackground(shape(PANEL, 21));
    p.setPadding(dp(16), dp(7), dp(16), dp(7));
    add(root, p, -2, gap);
    return p;
  }

  private void line(LinearLayout p) {
    View l = new View(this);
    l.setBackgroundColor(0xff302e3d);
    p.addView(l, -1, 1);
  }

  private void toggle(LinearLayout group, String key, String title, String sub, boolean def) {
    LinearLayout outer = row(false), words = row(true);
    outer.setMinimumHeight(dp(70));
    outer.setPadding(0, dp(12), 0, dp(12));
    add(words, text(title, 16, MAIN, true), -2, 0);
    add(words, text(sub, 13, MUTED, false), -2, 4);
    words.setPadding(0, 0, dp(12), 0);
    grow(outer, words);
    Switch sw = new Switch(this);
    sw.setSwitchMinWidth(dp(46));
    sw.setContentDescription(title);
    sw.setChecked(prefs.getBoolean(key, def));
    sw.setOnCheckedChangeListener((v, on) -> prefs.edit().putBoolean(key, on).apply());
    sw.setMinHeight(dp(46));
    outer.addView(sw);
    outer.setOnClickListener(v -> sw.toggle());
    add(group, outer, -2, 0);
  }

  private void select(int value) {
    for (int i = 0; i < 3; i++) {
      boolean on = i == value;
      modes[i].setSelected(on);
      modes[i].setTextColor(on ? INK : MUTED);
      ripple(modes[i], on ? ACCENT : Color.TRANSPARENT, 12);
    }
  }

  @Override
  protected void onCreate(Bundle b) {
    super.onCreate(b);
    prefs = getSharedPreferences("pet", MODE_PRIVATE);
    d = getResources().getDisplayMetrics().density;
    getWindow().setDecorFitsSystemWindows(false);
    ScrollView scroll = new ScrollView(this);
    scroll.setVerticalScrollBarEnabled(false);
    scroll.setOnApplyWindowInsetsListener(
        (view, insets) -> {
          Insets bars =
              insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
          int pad =
              Math.max(dp(19), (getResources().getDisplayMetrics().widthPixels - dp(490)) / 2);
          view.setPadding(pad + bars.left, bars.top, pad + bars.right, bars.bottom);
          return insets;
        });
    LinearLayout root = row(true);
    scroll.addView(root, -1, -2);
    root.setPadding(0, dp(15), 0, dp(24));
    LinearLayout title = row(false);
    grow(title, text("Юкино", 30, MAIN, true));
    status = text("", 13, MUTED, true);
    status.setPadding(dp(12), dp(7), dp(12), dp(7));
    title.addView(status);
    add(root, title, -2, 0);
    scene = new Scene(this);
    add(root, scene, 159, 16);
    action = text("", 17, INK, true);
    action.setGravity(Gravity.CENTER);
    action.setOnClickListener(v -> toggleService());
    add(root, action, 54, 12);
    LinearLayout looks = panel(root, 18);
    LinearLayout sizes = row(false);
    grow(sizes, text("Размер", 16, MAIN, true));
    TextView measure = text("", 14, ACCENT, true);
    sizes.addView(measure);
    add(looks, sizes, -2, 9);
    SeekBar size = new SeekBar(this);
    size.setMin(48);
    size.setMax(128);
    size.setProgress(prefs.getInt("size", 88));
    size.setContentDescription("Размер Юкино");
    size.setPadding(dp(9), 0, dp(9), 0);
    size.setOnSeekBarChangeListener(
        new SeekBar.OnSeekBarChangeListener() {
          public void onStartTrackingTouch(SeekBar s) {}

          public void onStopTrackingTouch(SeekBar s) {
            prefs.edit().putInt("size", s.getProgress()).apply();
          }

          public void onProgressChanged(SeekBar s, int n, boolean user) {
            measure.setText(n + " dp");
            scene.size = n;
            scene.invalidate();
            if (user && !s.isPressed()) prefs.edit().putInt("size", n).apply();
          }
        });
    scene.size = size.getProgress();
    measure.setText(scene.size + " dp");
    add(looks, size, 44, 0);
    line(looks);
    add(looks, text("Активность", 16, MAIN, true), -2, 14);
    LinearLayout strip = row(false);
    strip.setBackground(shape(0xff12121b, 14));
    strip.setPadding(dp(3), dp(3), dp(3), dp(3));
    String[] labels = {"Тихо", "Норма", "Чаще"};
    for (int i = 0; i < 3; i++) {
      final int n = i;
      TextView opt = modes[i] = text(labels[i], 14, MAIN, true);
      opt.setGravity(Gravity.CENTER);
      opt.setOnClickListener(
          v -> {
            prefs.edit().putInt("activity", n).apply();
            select(n);
          });
      strip.addView(opt, new LinearLayout.LayoutParams(0, -1, 1));
    }
    select(prefs.getInt("activity", 1));
    add(looks, strip, 48, 10);
    looks.setPadding(dp(16), dp(7), dp(16), dp(15));
    LinearLayout rules = panel(root, 12);
    toggle(rules, "ime", "На клавиатуре", "Запрыгивать на верхний край при наборе текста", true);
    line(rules);
    toggle(
        rules,
        "edges",
        "Прогулки по краям",
        "Юкино прыгает с края на край. Для старта удерживай её внизу экрана",
        true);
    line(rules);
    toggle(rules, "gravity", "Гравитация", "Падать после перетаскивания", true);
    line(rules);
    toggle(
        rules,
        "pass",
        "Пропускать касания",
        "Нажатия проходят сквозь Юкино. Перетаскивание отключается",
        false);
    line(rules);
    toggle(rules, "speech", "Реплики", "Иногда показывать короткие фразы из оригинала", false);
    TextView help = text("Как это работает", 15, ACCENT, true);
    help.setGravity(Gravity.CENTER);
    help.setOnClickListener(v -> help());
    ripple(help, 0, 14);
    add(root, help, 48, 10);
    setContentView(scroll);
    update();
  }

  private void help() {
    new AlertDialog.Builder(this)
        .setTitle("Юкино на экране")
        .setMessage(
            "Коснись Юкино для реакции или перетащи её пальцем. При выключенной гравитации она"
                + " останется там, где ты её отпустишь.\n\n"
                + "В режиме «Чаще» Юкино выбирает четыре занятия на месте между прогулками. Одно из"
                + " них — чтение.\n\n"
                + "В режимах «Норма» и «Чаще» Юкино иногда обходит весь экран. Удерживай её на полу"
                + " полсекунды, чтобы начать круг. Касание прервёт прогулку.\n\n"
                + "Во время набора Юкино пропускает касания к клавишам. Приложение получает от"
                + " Android высоту клавиатуры и не видит текст. Плавающая клавиатура может не"
                + " сообщать высоту.\n\n"
                + "Остановить Юкино можно здесь или из уведомления. Если HyperOS останавливает её в"
                + " фоне, проверь настройки расхода батареи для Юкино.")
        .setPositiveButton("Понятно", null)
        .setNeutralButton(
            "О приложении",
            (a, b) ->
                startActivity(
                    new Intent(
                        Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                        Uri.parse("package:" + getPackageName()))))
        .show();
  }

  private Boolean wasRunning;

  private void update() {
    boolean running = PetService.running;
    if (wasRunning != null && wasRunning == running) return;
    wasRunning = running;
    status.setText(running ? "●  На экране" : "○  Выключена");
    status.setTextColor(running ? 0xffa9efd3 : MUTED);
    status.setBackground(shape(running ? 0xff18312f : PANEL, 20));
    action.setText(running ? "Остановить Юкино" : "Запустить Юкино");
    action.setTextColor(running ? 0xffffc1cf : INK);
    ripple(action, running ? 0xff462936 : ACCENT, 18);
  }

  private void toggleService() {
    if (PetService.running) {
      stopService(new Intent(this, PetService.class));
      return;
    }
    if (Settings.canDrawOverlays(this)) {
      launch();
      return;
    }
    new AlertDialog.Builder(this)
        .setTitle("Поверх других приложений")
        .setMessage(
            "Чтобы Юкино появилась на рабочем столе, выбери «Юкино» в системном списке и разреши"
                + " показ поверх других приложений. Вернись сюда для запуска.")
        .setNegativeButton("Отмена", null)
        .setPositiveButton(
            "Открыть настройки",
            (a, b) -> {
              waiting = true;
              try {
                startActivity(
                    new Intent(
                        Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                        Uri.parse("package:" + getPackageName())));
              } catch (ActivityNotFoundException e) {
                waiting = false;
                Toast.makeText(
                        this,
                        "Разреши показ поверх окон в настройках приложений",
                        Toast.LENGTH_LONG)
                    .show();
              }
            })
        .show();
  }

  private void launch() {
    try {
      startForegroundService(new Intent(this, PetService.class));
      if (Build.VERSION.SDK_INT >= 33
          && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != 0
          && !prefs.getBoolean("asked", false)) {
        prefs.edit().putBoolean("asked", true).apply();
        requestPermissions(new String[] {Manifest.permission.POST_NOTIFICATIONS}, 101);
      }
    } catch (RuntimeException ex) {
      Toast.makeText(this, "Не удалось запустить Юкино. Проверь разрешения.", Toast.LENGTH_LONG)
          .show();
    }
  }

  @Override
  protected void onResume() {
    super.onResume();
    scene.active(true);
    ui.post(refresh);
    if (waiting) {
      waiting = false;
      if (Settings.canDrawOverlays(this)) launch();
    }
  }

  @Override
  protected void onPause() {
    ui.removeCallbacks(refresh);
    scene.active(false);
    super.onPause();
  }
}
