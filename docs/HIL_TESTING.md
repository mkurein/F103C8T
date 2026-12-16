# Проверка на Blue Pill

Для UART установи pyserial в виртуальное окружение: `python -m pip install pyserial`. Для SWD нужен OpenOCD в PATH. Сборка без платы: `python tools/hil.py build`. В Bash передай вариант через `HIL_VARIANT=embassy python tools/hil.py build`, в PowerShell перед запуском задай `$env:HIL_VARIANT = 'embassy'`. Поддерживаются rtos, superloop и embassy.

Для UART задай HIL_PROTO_PORT и HIL_LOG_PORT. В PowerShell это, например, `$env:HIL_PROTO_PORT = 'COM4'` и `$env:HIL_LOG_PORT = 'COM5'`. Подставь порты своего ПК. В Linux/macOS указываются устройства /dev/… . Допустимое значение HIL_BOARD здесь только f103.

Для работающей платы: `python tools/hil.py ping`, `python tools/hil.py status`, `python tools/hil.py log 5`. `python tools/hil.py diag` читает диагностику через SWD. На Windows запускай команды сборки из Git Bash, где доступны GNU Make, arm-none-eabi и стандартные команды оболочки.

**Внимание:** `python tools/hil.py test` перепрошивает STM32 и намеренно вызывает сбои и перезапуски. Запускай только на стенде. `test --no-flash` не перепрошивает, но всё равно может перезапускать плату.
