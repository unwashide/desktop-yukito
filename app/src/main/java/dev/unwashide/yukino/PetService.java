package dev.unwashide.yukino;

import android.app.*;
import android.content.*;
import android.content.pm.ServiceInfo;
import android.content.res.Configuration;
import android.hardware.display.DisplayManager;
import android.os.*;
import android.provider.Settings;
import android.view.*;
import android.widget.Toast;

public final class PetService extends Service {
  static boolean running;
  private static final String CHANNEL = "companion", STOP = "dev.unwashide.yukino.STOP";
  private PetOverlay pet;
  private boolean registered;
  private final BroadcastReceiver screens =
      new BroadcastReceiver() {
        public void onReceive(Context c, Intent i) {
          if (pet != null)
            pet.visible(
                !Intent.ACTION_SCREEN_OFF.equals(i.getAction())
                    && !getSystemService(KeyguardManager.class).isKeyguardLocked());
        }
      };

  private Notification notification() {
    NotificationManager nm = getSystemService(NotificationManager.class);
    NotificationChannel channel =
        new NotificationChannel(CHANNEL, "Юкино на экране", NotificationManager.IMPORTANCE_LOW);
    channel.setShowBadge(false);
    nm.createNotificationChannel(channel);
    int flags = PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT;
    PendingIntent open =
        PendingIntent.getActivity(this, 1, new Intent(this, MainActivity.class), flags);
    PendingIntent stop =
        PendingIntent.getService(
            this, 2, new Intent(this, PetService.class).setAction(STOP), flags);
    return new Notification.Builder(this, CHANNEL)
        .setContentTitle("Юкино на экране")
        .setContentText("Коснись для настройки")
        .setSmallIcon(R.drawable.star)
        .setColor(0xffb099ef)
        .setContentIntent(open)
        .setOngoing(true)
        .setOnlyAlertOnce(true)
        .setShowWhen(false)
        .addAction(new Notification.Action.Builder(null, "Остановить", stop).build())
        .build();
  }

  @Override
  public int onStartCommand(Intent intent, int flags, int startId) {
    if (intent == null || STOP.equals(intent.getAction()) || !Settings.canDrawOverlays(this)) {
      stopSelf();
      return START_NOT_STICKY;
    }
    if (pet != null) return START_NOT_STICKY;
    try {
      startForeground(
          10,
          notification(),
          Build.VERSION.SDK_INT >= 34 ? ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE : 0);
      Display display = getSystemService(DisplayManager.class).getDisplay(Display.DEFAULT_DISPLAY);
      Context overlay =
          createDisplayContext(display)
              .createWindowContext(WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY, null);
      pet = new PetOverlay(overlay, getSharedPreferences("pet", MODE_PRIVATE), this::failed);
      IntentFilter events = new IntentFilter(Intent.ACTION_SCREEN_OFF);
      events.addAction(Intent.ACTION_SCREEN_ON);
      events.addAction(Intent.ACTION_USER_PRESENT);
      if (Build.VERSION.SDK_INT >= 33)
        registerReceiver(screens, events, Context.RECEIVER_NOT_EXPORTED);
      else registerReceiver(screens, events);
      registered = true;
      pet.attach();
      running = true;
    } catch (RuntimeException e) {
      failed(e);
    }
    return START_NOT_STICKY;
  }

  private void failed(RuntimeException e) {
    android.util.Log.e("Yukino", "Overlay unavailable", e);
    Toast.makeText(
            this, "Не удалось показать Юкино. Проверь разрешение поверх окон.", Toast.LENGTH_LONG)
        .show();
    stopSelf();
  }

  @Override
  public void onConfigurationChanged(Configuration c) {
    super.onConfigurationChanged(c);
    if (pet != null) pet.recheck();
  }

  @Override
  public void onDestroy() {
    running = false;
    if (registered) unregisterReceiver(screens);
    if (pet != null) {
      pet.detach();
      pet = null;
    }
    stopForeground(STOP_FOREGROUND_REMOVE);
    super.onDestroy();
  }

  @Override
  public IBinder onBind(Intent i) {
    return null;
  }
}
