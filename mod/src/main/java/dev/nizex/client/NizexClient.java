package dev.nizex.client;

import dev.nizex.client.mixin.SimpleOptionAccessor;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientLifecycleEvents;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.fabric.api.client.rendering.v1.HudRenderCallback;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.util.InputUtil;
import org.lwjgl.glfw.GLFW;

public class NizexClient implements ClientModInitializer {
    public static Config CFG;
    public static KeyBinding MENU_KEY;
    private static boolean fullbrightActive = false;
    private static double savedGamma = 0.5;
    private static boolean sprintForced = false;

    @Override
    public void onInitializeClient() {
        CFG = Config.load();
        MENU_KEY = KeyBindingHelper.registerKeyBinding(new KeyBinding(
                "key.nizex.menu", InputUtil.Type.KEYSYM, GLFW.GLFW_KEY_RIGHT_SHIFT, "category.nizex"));
        ClientTickEvents.END_CLIENT_TICK.register(NizexClient::tick);
        HudRenderCallback.EVENT.register(Hud::render);
        // вернуть обычную яркость при выходе, чтобы в options.txt не осталось большое значение
        ClientLifecycleEvents.CLIENT_STOPPING.register(mc -> setFullbright(mc, false));
    }

    @SuppressWarnings("unchecked")
    private static void setGamma(MinecraftClient mc, double v) {
        ((SimpleOptionAccessor<Double>) (Object) mc.options.getGamma()).nizex$setValue(v);
    }

    private static void setFullbright(MinecraftClient mc, boolean on) {
        if (mc.options == null) return;
        if (on) {
            if (!fullbrightActive) {
                savedGamma = mc.options.getGamma().getValue();
                fullbrightActive = true;
            }
            setGamma(mc, CFG.fbBrightness);
        } else if (fullbrightActive) {
            setGamma(mc, savedGamma);
            fullbrightActive = false;
        }
    }

    private static void tick(MinecraftClient mc) {
        while (MENU_KEY.wasPressed()) {
            if (mc.currentScreen == null) mc.setScreen(new NizexMenuScreen());
        }
        Hud.tickCps(mc);
        setFullbright(mc, CFG.enabled(Module.FULLBRIGHT));

        if (mc.player == null) {
            sprintForced = false;
            return;
        }
        if (CFG.enabled(Module.TOGGLE_SPRINT) && mc.currentScreen == null
                && mc.options.forwardKey.isPressed() && !mc.player.isSneaking()) {
            mc.options.sprintKey.setPressed(true);
            sprintForced = true;
        } else if (sprintForced) {
            mc.options.sprintKey.setPressed(false);
            sprintForced = false;
        }
    }
}
