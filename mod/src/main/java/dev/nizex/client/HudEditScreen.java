package dev.nizex.client;

import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.text.Text;
import org.lwjgl.glfw.GLFW;

/** Редактор HUD: перетаскивай любой элемент мышкой куда хочешь. */
public class HudEditScreen extends Screen {
    private final Screen parent;
    private Module dragging = null;
    private int offX, offY;

    public HudEditScreen(Screen parent) {
        super(Text.literal("Edit HUD layout"));
        this.parent = parent;
    }

    @Override
    public boolean shouldPause() {
        return false;
    }

    @Override
    public void close() {
        NizexClient.CFG.save();
        client.setScreen(parent);
    }

    private int[] size(Module m) {
        return Hud.size(m, client, textRenderer);
    }

    private int[] pos(Module m) {
        int[] s = size(m);
        return NizexClient.CFG.pos(m, width, height, s[0], s[1]);
    }

    private static boolean in(double mx, double my, int x, int y, int w, int h) {
        return mx >= x && mx < x + w && my >= y && my < y + h;
    }

    @Override
    public void render(DrawContext ctx, int mx, int my, float delta) {
        ctx.fill(0, 0, width, height, 0x55000000);
        int acc = NizexClient.CFG.color();
        String hint = "Drag elements anywhere. Right Shift / Esc / Done to finish.";
        ctx.drawText(textRenderer, hint, (width - textRenderer.getWidth(hint)) / 2, 10, 0xFFFFFFFF, true);

        for (Module m : Module.values()) {
            if (!m.hud || !NizexClient.CFG.enabled(m)) continue;
            int[] s = size(m), p = pos(m);
            Hud.draw(ctx, m, p[0], p[1], client, textRenderer);
            boolean hot = m == dragging || in(mx, my, p[0], p[1], s[0], s[1]);
            int c = hot ? 0xFFFFFFFF : acc;
            ctx.fill(p[0] - 1, p[1] - 1, p[0] + s[0] + 1, p[1], c);
            ctx.fill(p[0] - 1, p[1] + s[1], p[0] + s[0] + 1, p[1] + s[1] + 1, c);
            ctx.fill(p[0] - 1, p[1], p[0], p[1] + s[1], c);
            ctx.fill(p[0] + s[0], p[1], p[0] + s[0] + 1, p[1] + s[1], c);
        }

        if (NizexClient.CFG.enabled(Module.CROSSHAIR)) Crosshair.draw(ctx, width / 2, height / 2, NizexClient.CFG);

        int by = height - 28;
        button(ctx, width / 2 - 104, by, 100, 18, "DONE", 0xFF2E9E4F, mx, my);
        button(ctx, width / 2 + 4, by, 100, 18, "RESET", 0xFF3A3A4C, mx, my);
    }

    private void button(DrawContext ctx, int x, int y, int w, int h, String label, int bg, int mx, int my) {
        ctx.fill(x, y, x + w, y + h, in(mx, my, x, y, w, h) ? bg + 0x202020 : bg);
        ctx.drawText(textRenderer, label, x + (w - textRenderer.getWidth(label)) / 2, y + 5, 0xFFFFFFFF, false);
    }

    @Override
    public boolean mouseClicked(double mx, double my, int button) {
        if (button != 0) return true;
        int by = height - 28;
        if (in(mx, my, width / 2 - 104, by, 100, 18)) {
            close();
            return true;
        }
        if (in(mx, my, width / 2 + 4, by, 100, 18)) {
            NizexClient.CFG.positions.clear();
            NizexClient.CFG.save();
            return true;
        }
        Module[] all = Module.values();
        for (int i = all.length - 1; i >= 0; i--) {
            Module m = all[i];
            if (!m.hud || !NizexClient.CFG.enabled(m)) continue;
            int[] s = size(m), p = pos(m);
            if (in(mx, my, p[0], p[1], s[0], s[1])) {
                dragging = m;
                offX = (int) mx - p[0];
                offY = (int) my - p[1];
                return true;
            }
        }
        return true;
    }

    @Override
    public boolean mouseDragged(double mx, double my, int button, double dx, double dy) {
        if (dragging != null) {
            int[] s = size(dragging);
            NizexClient.CFG.setPos(dragging, (int) mx - offX, (int) my - offY, width, height, s[0], s[1]);
            return true;
        }
        return super.mouseDragged(mx, my, button, dx, dy);
    }

    @Override
    public boolean mouseReleased(double mx, double my, int button) {
        if (dragging != null) {
            dragging = null;
            NizexClient.CFG.save();
            return true;
        }
        return super.mouseReleased(mx, my, button);
    }

    @Override
    public boolean keyPressed(int keyCode, int scanCode, int modifiers) {
        if (keyCode == GLFW.GLFW_KEY_RIGHT_SHIFT) {
            close();
            return true;
        }
        return super.keyPressed(keyCode, scanCode, modifiers);
    }
}
