# ScanSnap SV600: как устроен оригинальный Windows-стек

Дата исследования: 28 августа 2026 года.

В отчёте описано состояние Windows-драйвера на дату исследования. Актуальная реализация описана в [документации проекта](../docs/windows-driver-research.md). Исследовались официальные руководства PFU/Ricoh, пакеты ScanSnap Manager 7.2.60 и ScanSnap Home 4.0.0, Windows INF и DLL, декомпилированный код минидрайвера, фактические USB-устройства, живые сканы оригинального Windows-стека, Process Monitor trace и полученные в Linux кадры.

## Краткий вывод

1. Физически класть A4 горизонтально — штатный способ работы SV600, а не наш обходной путь. В оригинальном руководстве и SV600-секции актуальной ScanSnap Home Help размеры перечислены только как landscape: `A3L`, `A4L`, `A5L`. Лист кладётся лицом вверх, длинной стороной параллельно основанию, короткой стороной в глубину и центрируется по метке. Требования прижимать лист вплотную к корпусу в руководстве нет. Готовую страницу оригинальный софт обрезает и при необходимости поворачивает по распознанному тексту.

2. SV600 не фотографирует документ верхней USB-камерой. Высококачественное изображение формируется линейным цветным CCD: узкий луч LED и оптическая головка механически проходят по сцене строка за строкой. Отдельная USB Camera 640×480 служит для AGC, контроля положения/движения, отражений и автоматического обнаружения переворота страницы.

3. Растр из самого сканера ещё не является готовым «сканом». Для SV600 Windows-минидрайвер всегда задаёт аппаратное получение 300×300 dpi, после чего на ПК выполняет shading-коррекцию и отдельный двумерный remap каналов R, G и B с интерполяцией. Это одновременно исправляет геометрию оптики и цветное расхождение каналов. Выходные 150/200/600 dpi — режимы Windows-цепочки; 600 dpi не добавляет оптических деталей и требует программного масштабирования.

4. Затем другой слой оригинального ПО выделяет границы документа, обрезает фон, исправляет наклон, определяет ориентацию и цветовой режим. Книжная коррекция — ещё один, отдельный постпроцесс: распознавание модели раскрытой книги, dewarp, коррекция строк, удаление пальцев и ручная корректировка контрольных точек.

5. Нынешняя реализация Linux получает кадр до заводской поканальной коррекции Windows-минидрайвера и пытается заменить её общей перспективой и эмпирическими коэффициентами. Поэтому она способна выровнять контур листа, но не полностью повторяет оригинальную оптико-геометрическую модель: остаются хроматические контуры, локальная кривизна строк и неодинаковое качество по глубине.

6. Портретный A4 физически занимает почти всю глубину зоны: 297 из 300 мм. По официальной спецификации вертикальная оптическая разрешающая способность меняется с углом от 283 до 152 dpi. Поэтому дальний край портретного A4 неизбежно содержит меньше реальных деталей. Постобработка может исправить форму и масштаб, но не восстановить отсутствующую оптическую информацию.

## Штатная укладка документа

На страницах 347–351 Basic Operation Guide показаны фирменный Background Pad, рабочая зона 432×300 мм и положение обычного документа. Иллюстрация прямо показывает стандартный лист горизонтально и по центру сканера:

- [страница 347 — Background Pad и зона сканирования](https://origin.pfultd.com/downloads/IMAGE/manual/ix500/P3PC-6912-05ENZ2.pdf#page=347)
- [страница 348 — штатное положение стандартного документа](https://origin.pfultd.com/downloads/IMAGE/manual/ix500/P3PC-6912-05ENZ2.pdf#page=348)
- [страница 350 — допустимая зона 432×300 мм](https://origin.pfultd.com/downloads/IMAGE/manual/ix500/P3PC-6912-05ENZ2.pdf#page=350)
- [страница 351 — условия, влияющие на качество](https://origin.pfultd.com/downloads/IMAGE/manual/ix500/P3PC-6912-05ENZ2.pdf#page=351)
- [страница 600 — спецификация и landscape-размеры](https://origin.pfultd.com/downloads/IMAGE/manual/ix500/P3PC-6912-05ENZ2.pdf#page=600)

В перечне размеров старого руководства указаны `A4 (210 × 297 mm) landscape`, `A3 landscape`, `A5 landscape` и т. д. Актуальная веб-справка содержит два разных скрываемых списками моделей набора: обычные `A4 (210 × 297)`/`A5 (148 × 210)` находятся в HTML-блоке других ScanSnap, а блок `model_sv600` содержит только `Automatic detection (Maximum)`, `Automatic detection (A4/Letter landscape)`, `A3L (420 × 297)`, `A4L (297 × 210)`, `A5L (210 × 148)` и меньшие landscape-размеры. Следовательно, портретных фиксированных A3/A4/A5 у SV600 нет. Это согласуется с геометрией аппарата:

| Физическое положение A4 | Ширина вдоль основания | Глубина от основания | Практический результат |
|---|---:|---:|---|
| Landscape, штатное | 297 мм | 210 мм | Дальний край остаётся в более благоприятной части оптики; затем софт поворачивает страницу |
| Portrait | 210 мм | 297 мм | Лист почти доходит до предела 300 мм, где угол и потеря вертикального разрешения максимальны |

Оригиналу также нужны:

- фирменный матовый Background Pad, касающийся основания сканера;
- открытые белые эталонные площадки у основания — руководство отдельно предупреждает, что их закрытие ухудшает воспроизводимость цвета;
- неподвижный стол и отсутствие вибраций во время прохода линейного CCD.

Тёмный стол может быть виден в исходном полном кадре, но оригинальный flat-document workflow обязан определить четыре угла и удалить фон. Без штатного однородного коврика распознавание границы становится менее надёжным.

### A3, A4 и A5 без AUTO

Штатные фиксированные режимы SV600 существуют и не зависят от автоматического определения контура:

| Режим оригинального ПО | Физическая укладка | Номинальный результат |
|---|---|---|
| `A3L (420 × 297 mm)` | A3 поперёк, лицом вверх, центр по метке | один A3 landscape |
| `A4L (297 × 210 mm)` | A4 поперёк, лицом вверх, центр по метке | один A4 landscape; последующий auto-rotation может сделать страницу portrait |
| `A5L (210 × 148 mm)` | A5 поперёк, лицом вверх, центр по метке | один A5 landscape; последующий auto-rotation может сделать страницу portrait |

Верх текста на физически поперечном A4/A5 может смотреть влево или вправо: flat-document workflow умеет автоматически определять ориентацию по тексту. Для book correction автоматический поворот отключается, поскольку положение левой и правой страниц задаётся моделью разворота.

### Одна A4-страница из сшитого разворота

Штатная логика производителя не трактует фиксированный `A4L` как команду «взять левую или правую половину» раскрытой книги. Документированный workflow такой:

1. Раскрыть книгу горизонтально, лицом вверх, совместить корешок/центр всего разворота с центральной меткой.
2. Выбрать `Double-page spread (Book/Magazine)` и book correction.
3. Выбрать разделение как left-opening или right-opening page; программа автоматически находит линию корешка, её можно поправить контрольными точками.
4. Получить две отдельные страницы в одном многостраничном результате.
5. Если нужна только одна A4-страница, удалить ненужную штатной командой `Delete Page` в ScanSnap Home Viewer и сохранить результат.

Именно разделение разворота плюс удаление страницы является подтверждённым оригинальным сценарием. Фиксированный `A4L` при корешке по центру вырезал бы центральный прямоугольник, то есть части обеих страниц, и потому не решает эту задачу.

## Физическая архитектура SV600

На Astra Linux одновременно видны два независимых USB-устройства:

| Устройство | USB ID | Класс | Роль |
|---|---|---|---|
| ScanSnap SV600 | `04c5:128e` | vendor-specific | Управление сканированием и передача полноразмерного растра |
| USB Camera | `04c5:13ba` | USB Video Class | 640×480 YUYV: AGC, положение, движение страницы, отражения |

Официальный Product Story подчёркивает, что это не моментальный кадр камеры. Внутри движутся линейный CCD/объектив и узконаправленное LED-освещение. Глубокая резкость объектива помогает читать поверхность на разной высоте, но оптическое разрешение всё равно меняется с углом.

Декомпиляция `SV600Camera.exe` обнаружила команды и состояния `CMD_CAMERA_AGC`, `POS_AGC`, `POSCHK_AGC`, `IMG_GET`, `CHECK_MOVE_SCAN_AREA`, `CHECK_REFLECTION`, `IRLED_ON/OFF`. Сохранённый буфер имеет ровно 614400 байт, то есть `640 × 480 × 2` для YUYV. Эта камера не является источником 5104×3542 изображения.

## Архитектура оригинального Windows-ПО

Упрощённая цепочка выглядит так:

```text
USB 04c5:128e (CCD/LED scanner)
  -> стандартный USB kernel transport Windows
  -> SV600u-x64.dll (PFU STI user-mode minidriver)
       - команды устройству и banded transfer
       - AGC/shading
       - поканальная оптическая карта R/G/B
       - remap/interpolation и масштабирование
  -> PfuSsCtl.dll (ScanSnap Manager controller)
       - открытие STI-устройства
       - параметры задания
       - получение изображения полосами/callback
  -> PfuSsImgCtl.dll и алгоритмические DLL
       - crop/multi-crop, цвет, поворот, skew, border erase
       - flat document или book correction
  -> ScanSnap Manager / ScanSnap Home
       - preview, профиль, PDF/JPEG, OCR, управление результатом

USB 04c5:13ba (UVC camera)
  -> SV600Camera.exe
  -> AGC / POS / page-turn / reflection events для минидрайвера и GUI
```

### Почему это не обычный TWAIN-сканер под Windows

`SV600-x64.inf` регистрирует устройство в классе Image, подключает системную секцию `STI.USBSection` и COM-класс `SV600u-x64.dll` как `USDClass`. Это классическая Windows Still Image (STI) user-mode minidriver architecture. Значение `TwainDS` в INF является STI-метаданными и само по себе не доказывает наличие универсального TWAIN Data Source.

Официальная спецификация PFU прямо сообщает, что Windows-драйвер ScanSnap-specific и не поддерживает TWAIN/ISIS. Поэтому оригинальная Windows-архитектура всегда предполагала фирменный ScanSnap Manager/Home, а не NAPS2 или «Сканер Windows». Возможность работать через обычные GUI-программы в Linux появляется благодаря нашему SANE backend и не является восстановлением существовавшего Windows TWAIN API.

Microsoft описывает STI как низкоуровневую аппаратную абстракцию: vendor user-mode minidriver реализует `IStiUSD`, общается с USB kernel driver через `CreateFile`, `ReadFile`, `WriteFile` и `DeviceIoControl`, а верхний acquisition/UI-слой поставляет производитель.

## Управление сканером

В `SV600u-x64.dll` подтверждена модель `6000`, соответствующая SV600, и следующий класс действий:

1. Открытие vendor USB-интерфейса и проверка статуса/события кнопки.
2. Запуск/проверка `SV600Camera.exe`, AGC и позиционных проверок при нужном режиме.
3. Диагностическая команда `SET SCAN MODE` и управление IR LED.
4. Получение или загрузка shading-данных, установка LUT/gamma.
5. `MODE SELECT`, специальный `SET WINDOW`, включение лампы и `SCAN`.
6. Переход в режим передачи изображения командой, названной в бинарнике `GetImageData2Cmd`.
7. Получение данных полосами через `GetImageData2`, а не одним готовым JPEG/PDF.
8. Обработка полос внутри минидрайвера и передача выше по стеку.

Последовательность, уже восстановленная в SANE, действительно запускает механику и получает правильное полноразмерное поле. Но она пока воспроизводит главным образом протокол устройства, а не весь последующий Windows image pipeline.

## Какое изображение реально выходит из железа

Наблюдаемый Linux firmware-level поток:

- 5104×3542 пикселей;
- 8-битный цветной трёхканальный растр;
- примерно полная зона A3 при номинальных 300 dpi;
- содержит весь коврик/стол, а не только лист;
- лист выглядит перспективно/трапецеидально;
- каналы R/G/B заметно расходятся по положению;
- масштаб и резкость меняются по глубине.

Локальный пример сохранён как `dist/release/sv600-landscape-fine-raw-full.png`. Это хороший образец данных до эквивалента Windows optical correction, но называть его «точным выходом Windows-драйвера» неверно.

### Что делает Windows-минидрайвер до передачи наверх

Статический анализ `SV600u-x64.dll` дал прямые доказательства:

- для модели `6000` запрошенные пользователем разрешения сначала сводятся к аппаратным 300×300 dpi;
- присутствуют `LoadShadingDataFile`, `Get Shading Data`, `FactoryShadingCalibration`, `AndOnLoadShading` и IPP-примитивы LUT/filter;
- функция `MakeHorizonDistortionValue` строит шесть массивов: координатные/масштабные данные X и Y отдельно для R, G и B;
- таблица может читаться из файла, браться из встроенного массива или формироваться из калибровочных параметров;
- код сохраняет диагностические таблицы с заголовком `R, G, B, X` и вариантами до/после X magnification;
- рабочие kernels берут карту каждого канала и выполняют bilinear interpolation;
- одна реализация делает интерполяцию вручную, другая вызывает загруженный IPP `ippiRemap_8u_C1R` для трёх planar-каналов;
- DLL загружает `ippiResize_8u_C1R/C3R`, `ippiRemap_8u_C1R/C3R`, RGB/YUV/HLS, LUT и фильтры из `ippiSV600-x64.dll`; JPEG поддерживается через `ijlSV600-x64.dll`.

Следовательно, хроматические аберрации и плоская геометрия исправляются не одной общей гомографией. Оригинал применяет dense/per-line, per-channel coordinate mapping с заводскими параметрами.

### Как выглядит граница после минидрайвера

Живой Process Monitor trace одного скана A4L позволил обнаружить и перехватить границу между acquisition/controller и верхним image-processing worker. `PfuSsMon.exe` создаёт удаляемый файл вида
`%TEMP%\SSRawData\202608282054340689_f.raw`, после завершения записи `PfuSshImgProc.exe` открывает его и читает целиком. Несмотря на расширение `.raw`, это обычный JPEG:

| Свойство перехваченного `SSRawData` | Значение |
|---|---|
| Размер | `5816×2781` |
| Цвет | RGB, JPEG 4:4:4 без chroma subsampling |
| Плотность | `300×300 dpi` в JFIF 1.02 |
| EXIF/comment | отсутствуют |
| Размер файла | `3 570 918` байт |
| SHA-256 | `1a263f006b74886daf40d3115107ac1c2a743bc9cb655875483891ace927b090` |

Это не USB payload и не обязательно побайтовый возврат одной функции `SV600u`: перед записью `PfuSsMon` успевает упаковать результат в JPEG. Но это точный операционный вход `PfuSshImgProc`, то есть подтверждённая граница **после аппаратного acquisition/оптической коррекции и до окончательного crop/rotation/output processing**.

В нём видны весь стол и лист, форма ещё не приведена к A4 и текст не повёрнут. При этом тяжёлая хроматическая проблема уже устранена: в ближней, средней и дальней зонах лучшие целочисленные сдвиги R→G и B→G равны `(0,0)`, корреляция high-pass каналов `0.9966–0.9984`. Значит dense per-channel optical remap находится внутри acquisition/minidriver-части, а не является эффектом позднего A4 crop в ScanSnap Home.

Для того же физического прохода перехвачен и выход `JpgTmp`:

| Свойство результата `PfuSshImgProc` | Значение |
|---|---|
| Размер | `4958×7016`, уже portrait после text auto-rotation |
| Цвет | RGB, JPEG 4:2:0 |
| Плотность | `600×600 dpi` |
| Comment | `PFU ScanSnap Home #SV600` |
| Размер файла | `1 909 284` байта |
| SHA-256 | `d421806c92c83793fa80642704fba2b7063b8c825e5c1ff6ae931ac735e9c96a` |

Пара файлов `factory-a4l-driver-boundary.jpg` / `factory-a4l-postprocess-from-boundary.jpg` относится к одному нажатию Scan и поэтому является главным эталоном для будущего Linux pipeline. Первый файл доказывает, что заводская correction map применяется раньше; второй показывает отдельно поздние A4 crop, resize до 600 dpi, поворот и output JPEG.

Trace предыдущего прохода (`procmon-sv600-live.pml`) также фиксирует последовательность процессов и временных файлов:

```text
PfuSsMon.exe
  -> %TEMP%\SSRawData\<stamp>_f.raw       (corrected full scene, JPEG 300 dpi)
PfuSshImgProc.exe
  -> %TEMP%\MULTIPROCESSTEMP\JpgTmp\<stamp>_f.jpg
  -> PrevPath / BigPrevPath                (preview variants)
PfuSshImgMonitor.exe
  -> Preview.ini / ScanDataContent.ini     (orchestration and orientation metadata)
SshRegister.exe
  -> consumes JpgTmp/PDFTmp and registers or saves the result
```

В `Preview.ini` оригинал отдельно записал `RotatedDirF=3`; это подтверждает, что поворот — метаданные/операция верхнего слоя, а не изменение механики сканирования.

## Что делает ScanSnap Manager/Home после минидрайвера

Экспорты и импорты установленных DLL показывают разбиение функций:

| Модуль | Подтверждённая роль |
|---|---|
| `PfuSsCtl.dll` | Открытие STI device, параметры задания, `SsCtlGetBandedImg`, `SsCtlGetBandedImgFile`, callback-передача полос |
| `PfuSsImgCtl.dll` | `SsICGetSsImgProc`, `SsICGetSsImgProcEx`, `SsICGetSsImgCorrection`, single/multi crop и старт/окончание job |
| `P2iCrppr.dll` | `P2iCropping`, `P2iGetDocPos`, multi-document positions |
| `P2IDIGCROP.dll` | `P2iDigGetPos`, `P2iDigCrop`, `P2iBookCrop`, multi-crop |
| `P2IBSKEW.dll` | skew и rotation helpers |
| `P2IERASECLRBDR.dll` | удаление цветной/тёмной кромки |
| `P2IDOCTYP.dll` | определение типа документа |
| `PfuSsSRGB.dll` | цветовое преобразование/sRGB |
| `bookbound.dll` | `AutoModelExtraction`, `ManualModelExtraction`, `BookModelCorrection`, `ContentLineModelCorrection`, `DewarpedBookCropping`, `FingerRemoval` |
| `PfuBookCoordinateInfo.dll` | сохранение/чтение модели книги, углов и координат |
| `A4ToA3.dll` | объединение изображений и trim paper area |

Декомпиляция `PfuSsImgCtl` дополнительно подтверждает прямые вызовы `P2iDigGetPos`, `P2iMultiGetPos`, `P2iGetDocPosMulti`, `P2iDigCrop`, `LoadBookParameter` и отдельный `tagBOOK_MODEL` в API коррекции.

В руководстве workflow виден пользователю после сканирования:

- preview уже выделенных flat-document images;
- выбор «Crop and save flat document images as-is»;
- ручное исправление crop area и orientation;
- отдельный режим book correction с шестью контрольными точками/контуром;
- опциональная коррекция перекошенного текста.

Иллюстрации:

- [страница 352 — выбор flat-document результата после прохода](https://origin.pfultd.com/downloads/IMAGE/manual/ix500/P3PC-6912-05ENZ2.pdf#page=352)
- [страница 353 — crop/orientation/finger correction](https://origin.pfultd.com/downloads/IMAGE/manual/ix500/P3PC-6912-05ENZ2.pdf#page=353)
- [страницы 465–468 — интерактивная book correction](https://origin.pfultd.com/downloads/IMAGE/manual/ix500/P3PC-6912-05ENZ2.pdf#page=465)

Product Story объясняет автоматическую книжную модель: софт выделяет точный контур страниц и сопоставляет его с базой форм тысяч книг. Бинарный `bookbound.dll` подтверждает, что это отдельный PC-side алгоритм, а не функция прошивки сканера.

## Разрешение: почему 600 dpi не означает 600 оптических dpi

Официальные значения нужно разделять:

| Понятие | Значение для SV600 |
|---|---|
| Оптическое по горизонтали | примерно 285–218 dpi в зависимости от угла |
| Оптическое по вертикали | примерно 283–152 dpi в зависимости от угла |
| Номинальный hardware acquisition, подтверждённый кодом минидрайвера | 300×300 dpi |
| Output Normal / Better / Best / Excellent | 150 / 200 / 300 / 600 dpi для color/gray |

`Excellent 600 dpi` — размер выходной сетки, а не 600 независимых оптических деталей на дюйм. В ближней зоне он может дать более гладкое представление после remap, но в дальней зоне не превращает 152 оптических dpi в настоящие 600.

## Цвет, grayscale и black-and-white

Высококачественный сенсор и firmware-level поток цветные. Оригинальные Gray и B&W являются режимами обработки/выхода Windows-стека:

- Gray сохраняет 8-битную тональную информацию после получения color data;
- B&W включает threshold/error diffusion и может иметь удвоенную заявленную output resolution;
- Auto color detection находится в PC-side image pipeline.

Это согласуется с тем, что в установленном пакете есть `p2igr2mo.dll`, `ErrorDifusion.dll`, `MonoComp.dll`, а `SV600u` для модели 6000 всё равно выбирает 300 dpi color acquisition. Реализованный в Linux grayscale через преобразование цветного кадра по сути повторяет правильный архитектурный подход, хотя точная оригинальная матрица/тональная кривая ещё не воспроизведена.

## Почему текущий портретный A4 хуже внизу

Причины складываются:

1. Дальний край находится почти на 300 мм и физически читается под самым неблагоприятным углом.
2. Оптическая детализация вертикального направления там официально падает до порядка 152 dpi.
3. Различный optical path length меняет масштаб каждой строки; это именно тот эффект, для которого PFU запатентовала per-line magnification correction table.
4. R/G/B проходят немного разными траекториями, поэтому без заводского per-channel remap появляются цветные контуры.
5. Общая четырёхточечная гомография выпрямляет только проектную плоскость по углам, но не исправляет нелинейные и поканальные ошибки внутри листа.
6. Без Background Pad/эталонных площадок детектор контура, shading и цвет работают в худших условиях.

PFU patent US8736917 описывает вычисление optical path для каждой строки, таблицу main-scan magnification и bilinear interpolation относительно центра изображения. Это почти буквально совпадает с обнаруженными в `SV600u` таблицами и kernels. Patent US8503045 отдельно описывает выделение контура раскрытой книги, разделение страниц и curve correction. Патенты подтверждают семейство технологий и физическую модель, но не заменяют прямой trace конкретной версии DLL.

## Что уже доказано и что ещё нет

### Доказано официальной документацией

- A4 штатно кладётся landscape.
- Зона 432×300 мм, optical resolution меняется с углом.
- Используется линейный CCD и движущееся LED-освещение, а не обычная фотография.
- Windows ScanSnap driver не является универсальным TWAIN/ISIS backend.
- Crop, auto rotation, deskew, book correction и multi-document detection являются заявленными image-processing functions.
- Book correction применяется после физического прохода и может редактироваться вручную.

### Доказано статическим анализом оригинального пакета

- Отдельные scanner USB и UVC camera.
- STI COM user-mode minidriver и banded transfer.
- Принудительный hardware mode 300×300 для модели 6000.
- Shading, LUT, factory calibration и поканальные X/Y maps.
- Bilinear/IPP remap отдельно для R/G/B.
- Отдельные crop, skew, document type, book model/dewarp/finger-removal libraries.
- UVC camera 640×480 используется для AGC/POS/movement/reflection.

### Подтверждено прямым live-capture Windows boundary

- Linux 5104×3542 — firmware-level full field до эквивалента Windows dense optical correction.
- После acquisition/minidriver остаётся полноразмерная, но уже shading/remap-corrected сцена `5816×2781` при 300 dpi; оперативная передача верхнему worker выполнена как JPEG 4:4:4 под расширением `.raw`.
- `PfuSshImgProc` отдельно получает эту сцену, выполняет A4 crop/resize/rotation и выдаёт `4958×7016` при 600 dpi.
- Цветовые каналы совпадают уже в boundary-файле, до позднего A4 crop: тяжёлая Linux-«радуга» исправляется именно ранней заводской correction map.
- Основная разница качества текущего Linux backend с оригиналом — отсутствие заводской dense per-channel map, а не неправильный выбор одной гомографии.

### Подтверждено живым ScanSnap Home 4.0.0 и реальным SV600

28 августа 2026 года ScanSnap Home 4.0.0.24 запущен на физическом Windows-компьютере со сканером SV600:

- основной USB-интерфейс `04c5:128e` работает через оригинальный PFU STI-драйвер 1.0.0.19, опубликованный в Windows как `oem38.inf`; отдельная `USB Camera` `04c5:13ba` остаётся на Microsoft `usbvideo.sys`;
- живой список размеров при типе документа `Flat` содержит только активные `A3L`, `A4L`, `A5L` и другие landscape-размеры; портретные A4/A5 физически присутствуют в общем WPF-шаблоне, но для SV600 отключены и скрыты;
- при `Document type = Select later` из размеров доступны только `Automatic detection (Maximum)` и `Automatic detection (A4/Letter landscape)`; фиксированные размеры активируются после выбора `Flat`;
- штатные feed options включают `Flat`, `Double-page spread (Book/Magazine)`, сохранение разворота одной картинкой или разделение слева направо/справа налево, multi-document detection, fluorescent-flicker reduction и фирменную коррекцию skewed text для `Flat`, `Double-page spread` или `Both`;
- цветовые режимы: `Auto`, `Color`, `Gray`, `BlackAndWhite`; quality: `Auto`, `Normal`, `Fine`, `SuperFine`, `Excellent`; rotation: без поворота, по тексту (`Auto`) и фиксированные 90/180/270 градусов.

Создан отдельный исследовательский профиль, не изменяющий исходные профили пользователя:

```text
Flat / A4L (297 x 210 mm) / Normal scan
Color / Excellent / Rotation Auto / JPEG
Detect multiple documents: Off
Correct skewed text: On, target Flat
```

В XML Home это соответствует `PaperSize=1`, `Reso=600`, `ColMode=1`, `Rotate=1`, `Format=1`, `PaperDeskew=1`, `Crop=1`, `CropComplex=0`. Первый физический проход успешно создал JPEG `7016×4958`, 24-bit RGB, 600×600 dpi. Размер в пикселях точно соответствует `297×210 mm` при 600 dpi. EXIF UserComment равен `PFU ScanSnap Home #SV600`; SHA-256 сохранённого файла: `7096a7635f1f675b8dd16af92535f6ad6ac4f624e51113fef57e2ee70464281e`.

Во время первого прохода на столе лежали два A4 portrait рядом. Фиксированный A4L закономерно сохранил центральный прямоугольник 297×210 мм: правую часть левого листа и левую часть правого. Это живое подтверждение, что фиксированный `A4L` не ищет «подходящий A4» и не выбирает страницу разворота: для полного листа нужен один A4 landscape по центру. Отсутствие Background Pad не мешает проверить фиксированную геометрию, но пока не позволяет честно оценить фирменные auto-crop, contour detection и цвет у границ.

После правильной укладки одного A4 landscape тот же фиксированный профиль сохранил страницу как `4958×7016`: Home сначала получил A4L `7016×4958`, затем штатный `Rotation Auto` повернул его в portrait по тексту. На контрастных текстовых границах во всех трёх зонах листа лучший целочисленный сдвиг R→G и B→G равен `(0,0)` пикселей; корреляция high-pass каналов составляет `0.996–0.999`, а 95-й процентиль остаточной цветной каймы — около одного уровня из 255. Нормированный proxy резкости у ближней/дальней зон равен `39.55/39.25` по медиане и `60.30/58.49` по 90-му процентилю. С учётом разного текста в зонах это не лабораторный MTF, но тяжёлого нарастающего размытия и цветной «радуги» из Linux-версии в заводском результате нет.

Временное переключение того же профиля на `Gray` дало настоящий одноканальный `Format8bppIndexed` JPEG `4958×7016`, 600 dpi, а не RGB с тремя одинаковыми каналами. Следовательно, будущий Linux backend должен экспонировать полноценный 8-bit grayscale frame, а не только цветной scan с последующим преобразованием в GUI.

Контрольный проход `Automatic detection (A4/Letter landscape)` на том же листе дал `4958×7020` и практически полностью удалил видимую кромку стола, оставшуюся у фиксированного A4L из-за погрешности физического совмещения. Поканальные сдвиги также `(0,0)`, color-fringe p95 около `1/255`. Практический штатный выбор производителя поэтому таков: фиксированный `A4L` гарантирует точный прямоугольник 297×210 мм и требует точной укладки; `Automatic detection (A4/Letter landscape)` находит реальные края листа и лучше подходит для обычного GUI-сканирования без тёмной рамки. На тестовом светлом столе детектор сработал и без Background Pad, но PFU требует Pad для гарантированной надёжности и это нельзя считать заменой штатному фону.

Тот же физический A4 использован как неподвижная контрольная мишень для проверки фиксированных A5L и A3L. Это не тест правильной укладки листов этих форматов, а проверка реальных размеров output и профиля:

| Режим Home | XML `PaperSize` | Фактический output Excellent 600 dpi | Комментарий |
|---|---:|---:|---|
| `A5L (210×148 mm)` | `5` | `3494×4962` после text auto-rotation | исходный landscape-кадр повёрнут в portrait |
| `A4L (297×210 mm)` | `1` | `4958×7016` после text auto-rotation | точный штатный A4 |
| `A3L (420×297 mm)` | `8` | `9922×7012` landscape | полный широкий scan field |
| `Automatic detection (A4/Letter landscape)` | `28673` | `4958×7020` после detection/rotation | реальные края листа, без тёмной рамки |

Небольшая разница в несколько пикселей относительно математического `mm × 600 / 25.4` является поведением оригинального PFU pipeline и должна быть сохранена как эталон, а не «исправляться» округлением по нашей формуле.

### Сшитое дело, уложенное как один A4, без книжного режима

Отдельно проверен именно практический сценарий пользователя: верхняя нужная страница сшитого дела уложена как обычный A4 landscape, а дальний край следующей страницы немного выступает из-под неё. Профиль оставлен штатным `Flat / A4L`, без `Double-page spread`, book correction и page-turn.

Перехваченный corrected boundary `factory-bound-case-fixed-a4l-boundary.jpg` действительно показывает узкую белую полосу следующей страницы вдоль дальнего края и неровный край верхнего листа. Окончательный `factory-bound-case-fixed-a4l-result.jpg` имеет ровно один A4 `4958×7016` при 600 dpi после auto-rotation.

При этом `Flat / A4L` не распознаёт, какой лист в сшивке «первый», и не удаляет нижний лист как объект. Он берёт фиксированный физический прямоугольник A4. В данном тесте выступающая часть нижней страницы почти целиком слилась с белым полем и оказалась у границы crop, поэтому результат визуально выглядит как один A4; по самому краю всё же остаётся тонкая тёмная/фонная линия. Если на выступающей части будет текст, цвет или заметный шов и они попадут внутрь фиксированного прямоугольника, оригинальный `A4L` сохранит их — автоматически вычищать их он не будет.

Следовательно, для плоского сшитого дела этот режим пригоден без книжного интерфейса, если нужная страница точно совмещена с A4-зоной, а следующая выступает только пустым краем. Гарантия режима — один файл установленного размера A4, а не семантическое выделение только верхнего листа.

### Пока неизвестно точно

- USB payload до `SV600u` и точный lossless/banded буфер внутри минидрайвера до упаковки `SSRawData` в JPEG;
- boundary-размеры/форматы для всех остальных quality, Gray и B&W профилей; для исследованного A4L Color Excellent формат уже установлен точно;
- конкретный источник карты у этого экземпляра: встроенная таблица, factory data из устройства и/или их комбинация;
- точный порядок всех color, gamma, resize и JPEG stages в каждом профиле;
- изменился ли верхний app-layer порядок color/gamma/crop/book stages в текущем ScanSnap Home 4.0.0 относительно ScanSnap Manager 7.2.60; аппаратный `SV600u-x64.dll` подтверждён как побайтово тот же;
- оригинальные коэффициенты grayscale и B&W для каждого профиля.

## Как получить оставшиеся ответы без Windows VM

Для исследовательского сеанса достаточно физического Windows-компьютера или отдельной нативной загрузки Windows; постоянная Windows-система для работы сканера не требуется.

1. Снять USBPcap для `04c5:128e` и отдельный trace UVC `04c5:13ba`.
2. Инструментировать вход USB/полос в `SV600u` и внутреннюю границу до JPEG-упаковки; вход/выход верхнего worker теперь уже сохранён через `SSRawData`/`JpgTmp`.
3. Перехватить `SSRawData` для Gray, B&W, 300 dpi, A5L и A3L, чтобы отделить ранние и поздние color/resize stages.
4. Для точных grayscale/Auto Color коэффициентов использовать цветную калибровочную мишень: текущий чёрно-белый тестовый лист математически плохо различает возможные матрицы.
5. Для book contour/dewarp и finger removal нужен раскрытый том и желательно оригинальный Background Pad либо физически эквивалентный матовый фон.

После этого можно не «подбирать коэффициенты», а перенести в Linux точную последовательность:

```text
firmware RGB bands
  -> factory shading
  -> dense per-channel R/G/B optical remap
  -> requested output scale/color mode
  -> full corrected scan plane
  -> document detection/crop/deskew/rotation
  -> optional book/multi-document processing
```

## Практическое направление для будущей реализации

Изменения в проект в рамках этого исследования не вносились. Когда будет дано разрешение на реализацию, разумный порядок такой:

1. Зафиксировать штатное правило укладки: A3/A4/A5 только landscape, лицом вверх и по центру метки; не добавлять отсутствующее в руководстве требование прижимать лист к корпусу. Auto-rotate для плоских документов уже делает фирменный GUI/backend.
2. Использовать или воспроизвести Background Pad перед дальнейшей оценкой качества.
3. Сначала восстановить factory shading и dense per-channel remap в backend. Только затем оценивать crop/deskew.
4. Оставить SANE как интерфейс для NAPS2/«Сканера документов»: это даёт обычные GUI-программы, которых оригинальная Windows-модель не поддерживала.
5. Flat-document fixed A3L/A4L/A5L, Auto A4/Letter crop, Color/Gray/B&W и auto-rotation реализовать общей библиотекой обработки и экспонировать через SANE options.
6. Не переходить на standalone-only приложение: оно упростило бы сложный book UI, но лишило бы пользователя прямой работы через NAPS2 и другие SANE GUI. Целевая архитектура — общая acquisition/correction library, SANE frontend для обычных плоских документов и необязательная фирменноподобная companion GUI для книги, ручных контрольных точек, разделения разворота и page-turn detection.
7. UVC page-turn service и интерактивную book correction считать отдельными расширениями. Полноценная книжная модель действительно не помещается в стандартный SANE API, но это не причина дублировать обычное flat scanning отдельной программой.

## Исследованный пакет и воспроизводимость

Исследован полный installer:

- `WinManagerV72L60WW.exe`, ScanSnap Manager 7.2.60;
- SHA-256 `b5c262f03e80f6089577c55ff3739b2d1f3cb220d4d288a1f0331166e6294ea7`.

Основные файлы:

| Файл | SHA-256 |
|---|---|
| `SV600u-x64.dll` из полного installer/текущего Home 4.0.0 | `abee6d6cd8eb43f2512bad1b9fda9164afab5fc886992c6f9b6ee01134568f4c` |
| `ippiSV600-x64.dll` | `ee24c8e506706fb6d8267f3b749068e2235f36e453d6d5e4ef9ab0090c9a0854` |
| `ijlSV600-x64.dll` | `cdbe3b12fc852ac3316aefacadf757c350864eb43035eaa1a792fabf672df0b3` |
| `PfuSsCtl.dll` | `540c80da7674d1f72dcfb9efd992b0da4927ad7d64f6bc232c7c76601b998861` |
| `PfuSsImgCtl.dll` | `30823a3050b7a719ea170fc44167ec5690d6f7503dc248606352730127303729` |

INF сообщает `DriverVer=02/14/2014,1.0.0.19`.

28 августа 2026 года с официальной download page также скачан актуальный пакет:

- `WinSSHOfflineInstaller_4_0_0.exe`;
- заявленная и фактическая длина: `1 335 099 184` байта;
- версия файла/продукта: `4.0.0.24`;
- дата публикации: 14 июля 2026 года;
- SHA-256: `09a0d1832160f94f8c5a97572a0328028202da3d56c8178f4e1a6cdac58018d4`;
- Authenticode: `Valid`, подписант `PFU Limited`.

Offline wrapper содержит основной `WinSSHomeInstaller_4_0_0.exe` версии 4.0.0.24 и официальный InstallShield response-файл. На подключённом Windows host до установки главный `ScanSnap SV600` (`04c5:128e`) имеет problem code 28 — vendor driver отсутствует; отдельная `USB Camera` (`04c5:13ba`) исправно работает через Microsoft `usbvideo.sys`.

Штатный установщик Home завершился с кодом успеха, но фактически не импортировал `C:\Windows\SSDriver\SSMini\SV600-x64.inf`: в SetupAPI зафиксирован `0x00000002`, после чего мастер подключения бесконечно показывал `Connecting...`. Подписанный пакет извлечён непосредственно из того же официального installer (`SV600-x64.inf`, `sv600-x64.cat`, `SV600-x64.cab`), CAB раскрыт рядом с INF, а установка выполнена штатным `pnputil /add-driver ... /install`. Windows опубликовала пакет как `oem38.inf`; после этого устройство имеет class `Image`, service `usbscan`, problem code `0`, а ScanSnap Home установил USB-соединение со сканером.

После установки Home 4.0.0 извлечён его `SV600-x64.cab`. Аппаратный минидрайвер `SV600u-x64.dll` имеет длину `1 454 080` байт и побайтово идентичен DLL из полного ScanSnap Manager 7.2.60 (`cmp` без различий, тот же SHA-256 `abee...f4c`). То есть актуальный Home не заменил заводскую shading/dense per-channel optical correction новым алгоритмом: для старого Fujitsu USB ID `04c5:128e` он продолжает поставлять тот же минидрайвер 1.0.0.19 от 14 февраля 2014 года.

В старом Wine-prefix ранее присутствовала другая сборка той же версии длиной `1 453 056` байт и SHA-256 `b09fc089...`; именно её хэш был ошибочно записан в прежней версии таблицы. Выполненный Ghidra-анализ и сравнение с Home относятся к полному installer-варианту `abee...f4c`.

## Материалы исследования

- [Скрипт оценки резкости и смещения цветовых каналов](analyze_reference_scan.py)
- [Численные результаты для контрольных кадров](reference-scans/metrics.txt)
- [Параметры оптической коррекции и таблицы по каналам](reference-scans/optical-context/metadata.json)
- [Скрипт установки оригинального драйвера](install-sv600-windows-driver.ps1)
- [Порядок запуска и описание данных](README.md)

## Первичные источники

- [Официальная страница ScanSnap SV600 и спецификация](https://www.pfu.ricoh.com/global/scanners/scansnap/sv600/)
- [Штатная укладка документа и обязательность Background Pad](https://www.pfu.ricoh.com/imaging/downloads/manual/ss_webhelp/en/help/webhelp/topic/ope_scan_document_setting.html)
- [SV600-секция размеров, flat/book modes и split order](https://www.pfu.ricoh.com/imaging/downloads/manual/ss_webhelp/en/help/webhelp/topic/ope_screen_paperfeed.html?model=sv600)
- [Разделение книжного разворота на две страницы](https://www.pfu.ricoh.com/imaging/downloads/manual/ss_webhelp/en/help/webhelp/topic/ope_corrects_book_openingwide.html)
- [Удаление ненужной страницы в ScanSnap Home Viewer](https://www.pfu.ricoh.com/imaging/downloads/manual/ss_webhelp/en/help/webhelp/topic/ope_screen_viewer.html?model=sv600)
- [Официальный SV600 Product Story](https://www.pfu.ricoh.com/global/scanners/quality/images/sv600_development_en_20230823.pdf)
- [Официальный индекс руководств SV600](https://www.pfu.ricoh.com/global/scanners/scansnap/support/manuals/sv600.html)
- [Basic Operation Guide for Windows](https://origin.pfultd.com/downloads/IMAGE/manual/ix500/P3PC-6912-05ENZ2.pdf)
- [Advanced Operation Guide for Windows](https://origin.pfultd.com/downloads/IMAGE/manual/ix500/P3PC-4452-17ENZ2.pdf)
- [ScanSnap Home: окно Scan и доступные color/quality modes](https://www.pfu.ricoh.com/imaging/downloads/manual/ss_webhelp/en/help/webhelp/topic/ope_screen_scan.html?model=sv600)
- [Роль ScanSnap Home как scanner driver и desktop application](https://www.pfu.ricoh.com/imaging/downloads/manual/scansnap_help/en/pc/topic/su_info_ss_software.html)
- [Архив ScanSnap Manager для SV600](https://www.pfu.ricoh.com/global/scanners/scansnap/support/software/sv600w-setup-a.html)
- [Microsoft: Overview of STI Components](https://learn.microsoft.com/en-us/windows-hardware/drivers/image/overview-of-sti-components)
- [Microsoft: STI and WIA architecture](https://learn.microsoft.com/en-us/windows-hardware/drivers/image/overview-of-microsoft-sti-and-microsoft-wia)
- [Microsoft: kernel transport for still-image devices](https://learn.microsoft.com/en-us/windows-hardware/drivers/image/accessing-kernel-mode-drivers-for-still-image-devices)
- [Microsoft Sysinternals: Process Monitor](https://learn.microsoft.com/en-us/sysinternals/downloads/procmon)
- [PFU patent US8736917: per-line optical-path/magnification correction](https://patents.google.com/patent/US8736917)
- [PFU patent US8503045: boundary detection and book curve correction](https://patents.google.com/patent/US8503045B2/en)
