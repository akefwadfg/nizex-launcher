package dev.nizex.client;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import net.fabricmc.loader.api.FabricLoader;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.Map;

/** Настройки клиента. Файл: <папка игры>/config/nizex-client.json */
public class Config {
    // оформление
    public int accent = 0x8A3DFF;
    public boolean accentFromUser = false;
    public boolean rainbow = false;

    public Map<String, Boolean> modules = new HashMap<>();
    /** Позиции HUD-элементов: доли экрана 0..1 (x, y). Нет записи — позиция по умолчанию. */
    public Map<String, double[]> positions = new HashMap<>();

    // Fullbright
    public int fbBrightness = 12;

    // Custom Crosshair
    public int crossStyle = 0;        // 0 крест, 1 точка, 2 крест+точка, 3 круг
    public int crossSize = 6;
    public int crossThick = 2;
    public int crossGap = 3;
    public int crossColor = 0xFFFFFF;
    public boolean crossOutline = true;
    public boolean crossAccent = false;

    private static final Gson GSON = new GsonBuilder().setPrettyPrinting().create();

    private static Path file() {
        return FabricLoader.getInstance().getConfigDir().resolve("nizex-client.json");
    }

    public static Config load() {
        Config c = null;
        try {
            Path f = file();
            if (Files.exists(f)) c = GSON.fromJson(Files.readString(f), Config.class);
        } catch (Exception ignored) {
        }
        if (c == null) c = new Config();
        if (c.modules == null) c.modules = new HashMap<>();
        if (c.positions == null) c.positions = new HashMap<>();
        if (!c.accentFromUser) {
            String p = System.getProperty("nizex.accent");
            if (p != null && !p.isBlank()) {
                try {
                    c.accent = Integer.parseInt(p.trim().replace("#", ""), 16) & 0xFFFFFF;
                } catch (Exception ignored) {
                }
            }
        }
        return c;
    }

    public void save() {
        try {
            Files.createDirectories(file().getParent());
            Files.writeString(file(), GSON.toJson(this));
        } catch (Exception ignored) {
        }
    }

    public boolean enabled(Module m) {
        return modules.getOrDefault(m.name(), m.defaultOn);
    }

    public void toggle(Module m) {
        modules.put(m.name(), !enabled(m));
        save();
    }

    /** Позиция HUD-элемента в пикселях (левый верхний угол). */
    public int[] pos(Module m, int sw, int sh, int w, int h) {
        double[] p = positions.get(m.name());
        if (p != null && p.length == 2) {
            return new int[]{(int) Math.round(p[0] * Math.max(1, sw - w)), (int) Math.round(p[1] * Math.max(1, sh - h))};
        }
        if (m == Module.KEYSTROKES) return new int[]{6, sh - 6 - h};
        return new int[]{6, 6 + m.ordinal() * 18};
    }

    public void setPos(Module m, int x, int y, int sw, int sh, int w, int h) {
        x = Math.max(0, Math.min(sw - w, x));
        y = Math.max(0, Math.min(sh - h, y));
        positions.put(m.name(), new double[]{x / (double) Math.max(1, sw - w), y / (double) Math.max(1, sh - h)});
    }

    /** Цвет оформления 0xAARRGGBB. */
    public int color() {
        if (!rainbow) return 0xFF000000 | accent;
        float h = (System.currentTimeMillis() % 6000L) / 6000f;
        return 0xFF000000 | hsv(h, 0.65f, 1f);
    }

    public static int hsv(float h, float s, float v) {
        float r, g, b;
        int i = (int) (h * 6);
        float f = h * 6 - i, p = v * (1 - s), q = v * (1 - f * s), t = v * (1 - (1 - f) * s);
        switch (i % 6) {
            case 0 -> { r = v; g = t; b = p; }
            case 1 -> { r = q; g = v; b = p; }
            case 2 -> { r = p; g = v; b = t; }
            case 3 -> { r = p; g = q; b = v; }
            case 4 -> { r = t; g = p; b = v; }
            default -> { r = v; g = p; b = q; }
        }
        return ((int) (r * 255) << 16) | ((int) (g * 255) << 8) | (int) (b * 255);
    }
}
