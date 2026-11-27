package dev.nizex.client.mixin;

import net.minecraft.client.option.SimpleOption;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

/** Нужен для Fullbright: позволяет выставить яркость (gamma) выше обычного максимума. */
@Mixin(SimpleOption.class)
public interface SimpleOptionAccessor<T> {
    @Accessor("value")
    void nizex$setValue(T value);
}
