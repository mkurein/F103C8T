# C: суперцикл без FreeRTOS

`make VARIANT=superloop` создаёт `build/superloop/primGPT.elf`. В [fw_superloop.c](../Core/Src/fw_superloop.c) главная петля последовательно обслуживает UART, LED и системные проверки. Протокол тот же, что у FreeRTOS; PING заканчивается на ` superloop`, а в логе появляется `LOOP` со счётчиком проходов и временем работы.
