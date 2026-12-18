# Локальный подписанный пакет F103 Superloop

> **Обновление 18.12.2026.** Подписчик общий для всех плат и студий: `tools/sign_fw_package.py --target f103`
> (тот же файл в Pill-Studio, F103C8T, F411CE, H7-Studio). `tools/sign_superloop_pilot.py` оставлен и вызывает его.
> В Pill Studio пакет проверяется на экране «Подлинность ПО»: итог «ПОДЛИННОЕ / ОШИБОЧНОЕ / НЕ ПОДТВЕРЖДЕНО»,
> схема цепочки, «Прошить проверенный пакет» и сверка Flash по SWD — см. `FIRMWARE_TRUST_GUIDE.md` в Pill Studio.

Эксперимент для STM32F103C8T6. Выпуск платы, FLASH и настройки не меняются. Создать только после чистой сборки; скрипт не позволяет доказать, что произвольно указанный ELF действительно построен из HEAD. Используй отдельный чистый worktree и сохраняй лог команды сборки.

1. В отдельном чистом worktree собери `make VARIANT=superloop FW_VERSION=v0.6.2-pilot` в Git Bash с GNU Arm Embedded Toolchain. Версия в манифесте автоматически берётся из строки версии Superloop внутри ELF.
2. Создай отдельное Python-окружение, установи в нём `cryptography` и убедись, что доступен OpenSSL. Следующие команды создают **одноразовый** тестовый ключ P-256 вне репозитория. Не используй их для выпуска продукции.
3. PowerShell из корня worktree:

~~~powershell
$pilot = Join-Path ([IO.Path]::GetTempPath()) ("f103-pilot-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path "$pilot\signer", "$pilot\trust" -Force | Out-Null
$env:PILOT_KEY = Join-Path $pilot "signer\pilot-only.pem"
$env:PILOT_PUBLIC_KEY = Join-Path $pilot "trust\pilot-public.sec1"
$env:PILOT_PACKAGE = Join-Path $pilot "package"
openssl ecparam -name prime256v1 -genkey -noout -out $env:PILOT_KEY
if ($LASTEXITCODE) { throw "OpenSSL did not create the test key" }
python -c "import os; from pathlib import Path; from cryptography.hazmat.primitives import serialization as s; k=s.load_pem_private_key(Path(os.environ['PILOT_KEY']).read_bytes(), None); Path(os.environ['PILOT_PUBLIC_KEY']).write_bytes(k.public_key().public_bytes(s.Encoding.X962,s.PublicFormat.UncompressedPoint))"
if ($LASTEXITCODE) { throw "Public key export failed" }
python tools/sign_superloop_pilot.py --elf build/superloop/primGPT.elf --private-key "$env:PILOT_KEY" --security-counter 1 --out "$env:PILOT_PACKAGE"
if ($LASTEXITCODE) { throw "Package creation failed" }
python tools/test_superloop_elf.py
~~~

На проверяющий ПК передавай только готовый пакет и открытый ключ по отдельному доверенному каналу. Не передавай каталог `signer` и не добавляй его в Git. Дерево пакета должно содержать ровно три файла.

Подписывается точный JSON; файл подписи состоит из сырых 64 байт `r||s`. ELF переводится в непрерывный образ от 0x08000000 через физические адреса PT_LOAD; промежутки заполнены 0xFF, неподкреплённый файлами BSS не добавляется. Последующее чтение всего чипа, secure boot, запрет отката и аттестация не входят в пилот.

Проверка выполняется в отдельном локальном worktree Pill Studio: инструкция `FIRMWARE_TRUST_GUIDE.md` в корне [Pill Studio](https://github.com/mkurein/Pill-Studio). Тест сквозного CLI: `python tools/test_signed_pilot.py --studio <собранная-dev-Studio> --package <пакет> --trusted-key <отдельный SEC1> --private-key <одиночный-ключ-пилота>`. Тест временно создаёт негативные копии и не переписывает исходный пакет.
