package dev.unwashide.yukino;

import android.content.Context;
import android.graphics.*;
import java.io.*;
import java.util.*;
import org.json.*;

final class Atlas {
  private static Atlas instance;
  final Bitmap sheet;
  final int tile, columns;
  final Map<String, Clip> clips = new HashMap<>();

  static final class Clip {
    final int[] tiles, times;
    final int anchor;
    final boolean loop;

    Clip(JSONObject json) throws JSONException {
      anchor = json.getInt("anchor");
      loop = json.getBoolean("loop");
      JSONArray frames = json.getJSONArray("frames");
      tiles = new int[frames.length()];
      times = new int[frames.length()];
      for (int i = 0; i < tiles.length; i++) {
        JSONArray f = frames.getJSONArray(i);
        tiles[i] = f.getInt(0);
        times[i] = f.getInt(1);
      }
    }
  }

  static Atlas get(Context context) {
    if (instance == null) instance = new Atlas(context);
    return instance;
  }

  private Atlas(Context ctx) {
    try (InputStream png = ctx.getAssets().open("atlas.png");
        InputStream json = ctx.getAssets().open("frames.json");
        Scanner reader = new Scanner(json, "UTF-8").useDelimiter("\\A")) {
      sheet = BitmapFactory.decodeStream(png);
      JSONObject a = new JSONObject(reader.next());
      tile = a.getInt("size");
      columns = a.getInt("columns");
      JSONObject states = a.getJSONObject("states");
      Iterator<String> keys = states.keys();
      while (keys.hasNext()) {
        String key = keys.next();
        clips.put(key, new Clip(states.getJSONObject(key)));
      }
    } catch (Exception e) {
      throw new IllegalStateException(e);
    }
  }

  static final class Player {
    final Atlas atlas;
    final Rect src = new Rect(), dst = new Rect();
    final Paint paint = new Paint();
    String state;
    Clip clip;
    int index;
    long due;

    Player(Context ctx) {
      atlas = Atlas.get(ctx);
      play("idle", 0);
    }

    void play(String s, long now) {
      state = s;
      clip = atlas.clips.get(s);
      index = 0;
      due = now + clip.times[0];
    }

    boolean finished(long now) {
      if (now < due) return false;
      if (index + 1 == clip.tiles.length && !clip.loop) {
        due = Long.MAX_VALUE;
        return true;
      }
      index = (index + 1) % clip.tiles.length;
      due = now + clip.times[index];
      return false;
    }

    void draw(Canvas canvas, int left, int top, int size, boolean right) {
      int tile = clip.tiles[index], w = atlas.tile;
      int x = tile % atlas.columns * w, y = tile / atlas.columns * w;
      src.set(x, y, x + w, y + w);
      dst.set(left, top, left + size, top + size);
      canvas.save();
      if (right) canvas.scale(-1, 1, left + size * .5f, 0);
      paint.setFilterBitmap(false);
      canvas.drawBitmap(atlas.sheet, src, dst, paint);
      canvas.restore();
    }
  }
}
