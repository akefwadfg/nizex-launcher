package dev.nizex.client;

public enum Module {
    FPS("FPS Counter", "Frames per second", true, true, false),
    CPS("CPS", "Clicks per second", false, true, false),
    COORDS("Coordinates", "Your XYZ position", false, true, false),
    PING("Ping", "Latency to server", false, true, false),
    CLOCK("Clock", "Real time", false, true, false),
    KEYSTROKES("Keystrokes", "WASD display", false, true, false),
    TOGGLE_SPRINT("Toggle Sprint", "Auto sprint forward", false, false, false),
    FULLBRIGHT("Fullbright", "Raises brightness", false, false, true),
    CROSSHAIR("Custom Crosshair", "Your own crosshair", false, false, true);

    public final String title;
    public final String desc;
    public final boolean defaultOn;
    /** HUD-элемент: его можно двигать в редакторе HUD. */
    public final boolean hud;
    /** Есть страница настроек (кнопка OPTIONS). */
    public final boolean options;

    Module(String title, String desc, boolean defaultOn, boolean hud, boolean options) {
        this.title = title;
        this.desc = desc;
        this.defaultOn = defaultOn;
        this.hud = hud;
        this.options = options;
    }
}
