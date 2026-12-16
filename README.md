# primGPT для Blue Pill STM32F103C8T6

Самостоятельный проект прошивки: Cortex-M3, 72 МГц, 64 КБ Flash, 20 КБ RAM. Исходники и установщик [Pill Studio](https://github.com/mkurein/Pill-Studio) находятся отдельно. В Studio выбери Blue Pill и профиль primGPT, затем укажи корень этого проекта.

## Сборка без платы

Нужны GNU Make, GNU Arm Embedded Toolchain (arm-none-eabi-gcc, arm-none-eabi-objcopy, arm-none-eabi-size) и стандартные команды оболочки. На Windows можно собрать в Git Bash, добавив make и компилятор STM32CubeIDE в PATH. Для Embassy нужны Cargo и Rust, например через [rustup](https://rustup.rs/).

~~~sh
rustup target add thumbv7m-none-eabi
make -j8 all3
~~~

| Вариант | Команда | ELF |
|---|---|---|
| FreeRTOS | make VARIANT=rtos | build/primGPT.elf |
| Суперцикл на C | make VARIANT=superloop | build/superloop/primGPT.elf |
| Rust + Embassy | make VARIANT=embassy | build/embassy/primGPT.elf |

Сборка не прошивает плату. Не регенерируй CubeMX-файлы автоматически: в исходниках есть ручные правки.

- SWD / ST-Link: прошивка и отладка через OpenOCD.
- USART1 38400 8N1: PA9 → RX адаптера, PA10 ← TX. Бинарные команды с CRC16, не текстовый терминал.
- USART3 115200 8N1: PB10 → RX второго адаптера. Здесь BOOT, Tick и диагностика.
- UART с логикой 3,3 В, общая земля. Внешней SPI-памяти на стенде нет.

[Проверка на плате](docs/HIL_TESTING.md) · [Протокол](docs/PROTOCOL.md) · [Rust + Embassy](docs/EMBASSY.md) · [Первый урок Rust](docs/RUST_FIRST_LESSON.md)

## Происхождение и лицензии

Снимок прошивок из публичного [Pill Studio @ 9874026](https://github.com/mkurein/Pill-Studio/tree/98740261735c359d867bb1fb376e665300dfe1e6), отобранный для Blue Pill. Сборки проверены без подключения к плате.

Уведомления и лицензии стороннего кода оставлены на месте: [STM32 HAL](Drivers/STM32F1xx_HAL_Driver/LICENSE.txt), [CMSIS](Drivers/CMSIS/LICENSE.txt), [STM32F1 CMSIS Device](Drivers/CMSIS/Device/ST/STM32F1xx/LICENSE.txt), [FreeRTOS](Middlewares/Third_Party/FreeRTOS/Source/LICENSE). В исходном снимке не было общей лицензии проекта. Этот перенос не добавляет её и не меняет права на исходники. Зависимости Rust перечислены в embassy/Cargo.lock.
