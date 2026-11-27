package dev.nizex.client;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.font.TextRenderer;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.network.PlayerListEntry;
import net.minecraft.client.render.RenderTickCounter;
import org.lwjgl.glfw.GLFW;

import java.time.LocalTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayDeque;

/** HUD-модули. Каждый элемент можно двигать в редакторе HUD (Edit HUD layout). */
public final class Hud {
    private static final ArrayDeque<Long> LEFT = new ArrayDeque<>();
    private static final ArrayDeque<Long> RIGHT = new ArrayDeque<>();
    private static boolean lastL, lastR;

    private Hud() {
    }

    public static void tickCps(MinecraftClient mc) {
        long handle = mc.getWindow().getHandle();
        boolean l = GLFW.glfwGetMouseButton(handle, GLFW.GLFW_MOUSE_BUTTON_LEFT) == GLFW.GLFW_PRESS;
        boolean r = GLFW.glfwGetMouseButton(handle, GLFW.GLFW_MOUSE_BUTTON_RIGHT) == GLFW.GLFW_PRESS;
        long now = System.currentTimeMillis();
        if (mc.currentScreen == null) {
            if (l && !lastL) LEFT.add(now);
            if (r && !lastR) RIGHT.add(now);
        }
        lastL = l;
        lastR = r;
        while (!LEFT.isEmpty() && now - LEFT.peekFirst() > 1000) LEFT.pollFirst();
        while (!RIGHT.isEmpty() && now - RIGHT.peekFirst() > 1000) RIGHT.pollFirst();
    }

    public static String line(Module m, MinecraftClient mc) {
        switch (m) {
            case FPS:
                return "FPS: " + mc.getCurrentFps();
            case CPS:
                return "CPS: " + LEFT.size() + " | " + RIGHT.size();
            case COORDS:
                if (mc.player == null) return "XYZ: -";
                return "XYZ: " + mc.player.getBlockX() + " " + mc.player.getBlockY() + " " + mc.player.getBlockZ();
            case PING: {
                if (mc.player == null || mc.getNetworkHandler() == null) return "Ping: 0 ms";
                PlayerListEntry e = mc.getNetworkHandler().getPlayerListEntry(mc.player.getUuid());
                return "Ping: " + (e == null ? 0 : e.getLatency()) + " ms";
            }
            case CLOCK:
                return LocalTime.now().format(DateTimeFormatter.ofPattern("HH:mm"));
            default:
                return null;
        }
    }

    public static int[] size(Module m, MinecraftClient mc, TextRenderer tr) {
        if (m == Module.KEYSTROKES) return new int[]{58, 38};
        String s = line(m, mc);
        return new int[]{tr.getWidth(s == null ? "" : s) + 10, 15};
    }

    public static void draw(DrawContext ctx, Module m, int x, int y, MinecraftClient mc, TextRenderer tr) {
        int color = NizexClient.CFG.color();
        if (m == Module.KEYSTROKES) {
            int k = 18, gap = 2;
            key(ctx, tr, "W", x + k + gap, y, k, mc.options.forwardKey.isPressed(), color);
            key(ctx, tr, "A", x, y + k + gap, k, mc.options.leftKey.isPressed(), color);
            key(ctx, tr, "S", x + k + gap, y + k + gap, k, mc.options.backKey.isPressed(), color);
            key(ctx, tr, "D", x + 2 * (k + gap), y + k + gap, k, mc.options.rightKey.isPressed(), color);
            return;
        }
        String s = line(m, mc);
        if (s == null) return;
        int w = tr.getWidth(s) + 10;
        ctx.fill(x, y, x + w, y + 15, 0x66000000);
        ctx.fill(x, y, x + 2, y + 15, color);
        ctx.drawText(tr, s, x + 6, y + 4, color, true);
    }

    private static void key(DrawContext ctx, TextRenderer tr, String label, int x, int y, int size, boolean down, int color) {
        ctx.fill(x, y, x + size, y + size, down ? ((color & 0x00FFFFFF) | 0xAA000000) : 0x66000000);
        ctx.fill(x, y + size - 1, x + size, y + size, color);
        ctx.drawText(tr, label, x + (size - tr.getWidth(label)) / 2, y + (size - 8) / 2, 0xFFFFFFFF, true);
    }

    public static void render(DrawContext ctx, RenderTickCounter tickCounter) {
        MinecraftClient mc = MinecraftClient.getInstance();
        if (mc.player == null || mc.options.hudHidden) return;
        TextRenderer tr = mc.textRenderer;
        int sw = ctx.getScaledWindowWidth(), sh = ctx.getScaledWindowHeight();
        Config cfg = NizexClient.CFG;

        for (Module m : Module.values()) {
            if (!m.hud || !cfg.enabled(m)) continue;
            int[] sz = size(m, mc, tr);
            int[] p = cfg.pos(m, sw, sh, sz[0], sz[1]);
            draw(ctx, m, p[0], p[1], mc, tr);
        }

        if (cfg.enabled(Module.CROSSHAIR) && mc.currentScreen == null && mc.options.getPerspective().isFirstPerson()) {
            Crosshair.draw(ctx, sw / 2, sh / 2, cfg);
        }
    }
}
