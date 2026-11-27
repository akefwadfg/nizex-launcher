package dev.nizex.client;

import net.minecraft.client.gui.DrawContext;

import java.util.ArrayList;
import java.util.List;

/** Свой прицел: крест / точка / крест+точка / круг. Размер, толщина, зазор, цвет, обводка. */
public final class Crosshair {
    private Crosshair() {
    }

    public static void draw(DrawContext ctx, int cx, int cy, Config c) {
        int col = 0xFF000000 | (c.crossAccent ? (c.color() & 0xFFFFFF) : (c.crossColor & 0xFFFFFF));
        int t = Math.max(1, c.crossThick), s = Math.max(1, c.crossSize), g = Math.max(0, c.crossGap);
        int x0 = cx - t / 2, y0 = cy - t / 2;
        List<int[]> r = new ArrayList<>();
        switch (c.crossStyle) {
            case 1 -> {
                int d = Math.max(1, s / 2);
                r.add(new int[]{cx - d / 2, cy - d / 2, d, d});
            }
            case 3 -> circle(r, cx, cy, s, t);
            default -> {
                r.add(new int[]{x0, y0 - g - s, t, s});
                r.add(new int[]{x0, y0 + t + g, t, s});
                r.add(new int[]{x0 - g - s, y0, s, t});
                r.add(new int[]{x0 + t + g, y0, s, t});
                if (c.crossStyle == 2) r.add(new int[]{x0, y0, t, t});
            }
        }
        if (c.crossOutline && c.crossStyle != 3) {
            for (int[] q : r) ctx.fill(q[0] - 1, q[1] - 1, q[0] + q[2] + 1, q[1] + q[3] + 1, 0xFF000000);
        }
        for (int[] q : r) ctx.fill(q[0], q[1], q[0] + q[2], q[1] + q[3], col);
    }

    private static void circle(List<int[]> r, int cx, int cy, int rad, int t) {
        int ri = rad - t;
        for (int dy = -rad; dy <= rad; dy++) {
            int outer = (int) Math.round(Math.sqrt(rad * rad - dy * dy));
            if (ri > 0 && Math.abs(dy) < ri) {
                int in = (int) Math.round(Math.sqrt(ri * ri - dy * dy));
                r.add(new int[]{cx - outer, cy + dy, Math.max(1, outer - in), 1});
                r.add(new int[]{cx + in, cy + dy, Math.max(1, outer - in), 1});
            } else {
                r.add(new int[]{cx - outer, cy + dy, 2 * outer + 1, 1});
            }
        }
    }
}
