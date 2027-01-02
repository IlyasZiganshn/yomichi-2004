# Ёмити 2004: аудит и проект полной архитектурной перестройки

Дата: 2 января 2027. Объект: публичный R59b и рабочий R64b source draft. Визуальный эталон качества — Afterlight — Piscine des Ormes, оригинальная японская локация остаётся собственной.

## Вердикт

У проекта есть осмысленные технические компоненты, но текущая схема плохо масштабируется на большой фотореалистичный квартал. Критическая проблема не сводится к цвету, дождю, отсутствию RTX или одному неудачному дереву. Рантайм просит целый район до входа игрока, исполняет старую и новую схемы освещения параллельно, вшивает идентичность геометрии в порядок треугольников и специальные исключения, содержит несколько поколений physical fields и ручных ветвлений. Цена любого существенного изменения мира растёт; патчинг одного фасада не превращается автоматически в прогресс всей улицы.

Правильная цель — оригинальный новый renderer/content pipeline, экспериментальный vertical slice, затем замена квартала за кварталом. Сохранять проверенные C++ light transport, exact asset provenance, хеши, authored input, полезные игровые взаимодействия, управление и аудио. Перенести это в новые контракты, а не копировать старые shaders или начинать с пустого примитивного города.

## Что проверено непосредственно

- Git checkout: R59b `b90abe63ff1402d1301a90c9a71aebf235c3690b` (gh-pages). R64b `8b2898ee7659d31497679c3feab503ab7478169e`. Манифесты SHA-256 соответственно `da3eecc438e3308a1509a0a2aabce8ce4841f3122ad3c0aa2a625c69e9c3b580` и `a80905955b67e06cb09215d7ffd49212c84e74895acc2d1af920d8c88b3db266`.
- Прочитаны renderer/import loader, dependency/visibility code, physics and interaction entry, manifest, material descriptors и реальные GLB source files. Все 1 680 записей R59b и 1 689 записей R64b совпали по размеру и SHA. Это проверка байтов, а не визуального качества или актуальности всех физических карт.
- В облачном браузере публичная игра сообщила об отсутствии WebGL2, а настоящая страница Afterlight об отсутствии WebGPU adapter. В локальном cloud executor отсутствует браузерный бинарник, несмотря на установленный wrapper. Аппаратный и непосредственный visual A/B не проведён; нет измерений FPS, cold start, runtime GPU memory, реальных кадров или звука.
- Обзор создателя Afterlight: https://developers.openai.com/showcase/afterlight и демонстрация https://afterlight-piscine-des-ormes.openai.chatgpt.site/. Официальный разбор описывает C++ path tracer для статического переотражения, lightmap, зеркальный render для воды, отдельный расчёт динамического рассеяния от фонаря, цветную трансмиссию света, моделирование волн. Это описание методов сцены, не доказательство универсального realtime path tracing или характеристик текущей версии движка.
- Оценки геометрии/теней/повторов/вечернего блеска из handover являются предыдущими наблюдениями проекта, а не новыми самостоятельно проверенными кадрами.

## Числа, полученные из исходников

| Метрика | R59b | R64b |
|---|---:|---:|
| Files в манифесте | 1 680 | 1 689 |
| Сумма размеров файлов (bytes) | 876 497 480 | 872 917 696 |
| Уникальные SHA-256 | 876 | 905 |
| Байт-в-байт повторяющиеся aliases (bytes) | 267 699 639 | 237 854 453 |
| Моделей в placements | 167 | 169 |
| Размещений | 1 102 | 1 139 |
| Сумма declared transferBytes GLB | 107 139 185 | 110 265 900 |
| Сумма decodedBytes GLB | 387 886 652 | 391 074 680 |
| Импортированные triangle instances из GLB, без legacy | 5 362 072 | 5 513 121 |
| Native canonical triangles | 406 979 | 406 979 |

Размеры файлов — не замер сетевого трафика. Дубликаты могут быть намеренными cache aliases. Теоретически возможно убрать 227 МиБ физических копий из R64b в будущем content-addressed package, но не обещать соответствующее сокращение холодного трафика. Декодированные GLB bytes — не VRAM. Triangle instances — сводка из glTF accessors + placements; не фактические draw-call triangles или число геометрии native bake.

R64b: импортированные nature assets дают 2 532 072 triangle instances, architecture 2 164 779. Три экземпляра одного сложного kuro-matsu составляют 457 473 треугольника. Два horizon architecture assets дают 464 627 суммарно. 39 экземпляров каждого из двух understory-мешей дают более 400 тыс. треугольников вместе. Высокополигональная растительность нужна около игрока, но не на всех дистанциях. В 47 architecture models только три модели имеют по два экземпляра в placements; следовательно голая статистика не подтверждает массового повторения домов. Повторение визуальных мотивов может быть внутри крупных meshes, материалов или компонентов и требует визуального контроля.

## Фундаментальные дефекты

### P0. Неограниченный runtime scene residency

`imports-render.mjs:166–171`: очередь строится из всех doc.models, каждый GLB полностью загружается и декодируется прежде завершения createImportsRenderer. Мип-пейджинг и software occlusion сокращают часть GPU деталей/отрисовки, но не заменяют поячеечную геометрическую загрузку. `render.js:101–105` одновременно получает native scene, light and back fields и base material images; native vertex buffer загружается целиком. `chunks.js` строит packet index уже внутри браузера. Это приводит к зависимости cold start от всего района и пиков CPU/GPU.

Замена: один content-addressed manifest, cell compiler, global inventory и dependency-union (mesh, material pages, light charts, shadow caster set, collision); preload HLOD + near required cells; асинхронный decode/upload queue и отдельные реальные CPU/GPU budgets. Приоритет видимых, критичных для ходьбы и shadow/reflection cells, затем прогноз движения. Hysteresis, отмена лишних запросов, eviction по refcount, сохранение fallback до полной готовности зоны. Два глобальных terrain models охватывают область до ±680 м и ±220 м: их нельзя считать локальной геометрией по центру. Их нужно перепаковать в отдельные terrain patches с швами, общими LOD границами и тенями. В коде нового этапа это явно global dependency, а не скрытое отбрасывание большого объекта.

### P0. Legacy triangle/instance identity и разорванный build graph

`render.js:20` получает baked triangle ID из gl_VertexID/3; там же ручной диапазон 204320–204392 для анимируемого ремонта. `chunks.js` вынужден сохранять vertex ID. `imports-render.mjs:196–200` передаёт legacy instance ordinal в vertexGI, а разные шейдеры/поля согласуются изрядным числом версионных суффиксов и SHA. Перекомпоновка может бесшумно испортить привязки. R64b прямо объявлен source draft с физически устаревшими полями.

Замена: отдельные stable scene, instance, primitive, receiver, chart IDs. Документировать ABI и версию, файл dependency provenance связывает geometry/material source hash, mode, sun/sky/capture parameters и baked result hash. Никаких привязок интерактивности к диапазонам глобальных индексов. Полная сборка единым DAG, с кешем от входных digest и atomic pack; световые поля invalidated при изменении их входа. Миграцию делать без перестановки original IDs до полного перехода.

### P0. Освещение и shader architecture

`render.js:30–63` использует legacy material conventions, отдельные ветки native, foliage, glass, metal, pavement; жёсткие координатные условия ground receivers, нормали и материал-специфические коэффициенты. `imports-render.mjs:55–128` использует другую PBR convention, нескольких set of probes, maps, diffuse/contact blend и стекольные проходы. `town-field.mjs` формирует до 24 кандидатов, видимость по range, отдельные loops для diffuse/specular и parallax correction. Это реальная сложность, но без аппаратного профиля нельзя назвать точную причину предыдущего X3511. Смешение поля и AO, затенения и energy split требует сверки против reference integrator. Наличие C++ tracer не доказывает равенства real-time и офлайн изображений.

Замена: единый linear HDR material ABI с glTF-based baseColor, roughness, metalness, normal, occlusion, transmission, emission. Тестовые сферы и пластины в точно измеренном свете; diffuse/GGX energy normalization + Smith visibility и проверка white furnace; indirect irradiance и direct sun раздельно, bake не содержит запечённый повторный прямой свет. Особо: native/README.md и transport.cpp в main подтверждают исторический ABI irradiance/π и sunOverPi. Новый контракт хранит E, не E/π; на миграции требуется явное преобразование ×π один раз, после проверки provenance каждого поля. Нельзя подключать старые поля напрямую. Световая карта для near surfaces, irradiance volumes/visibility-aware probes для moving and far surfaces, specular environment capture с явной parallax/occlusion, локальные reflection cameras для достаточно гладких поверхностей, SSR только при проверке устойчивости и fallback. Тонкое стекло и объёмные диэлектрики — разные material paths. Физическая экспозиция и tone map одна на весь кадр. Новые алгоритмы профилировать сравнением с независимым C++ ground truth до внедрения.

Рекомендован кандидат WebGPU для новой pipeline: GPU culling/indirect draw, эффективные buffer/texture arrays, compute passes там, где замеры показывают пользу. Не делать WebGPU единственным способом входа до проверки устройств. Сохранить работающий compatibility baseline WebGL2; доказать выигрыш одинаковыми сценами и измерениями. Не выдавать переключение API за графическое улучшение.

### P0. Художественный фундамент

Afterlight создаёт убедительное пространство не эффектами поверх случайной формы, а правдоподобным масштабом, материалами, затенением и причинностью света. «Ёмити» отличается открытым пространством: здесь важнее согласованность солнца/неба, наружного горизонта, плотности города, глубины помещений и микротени растений. Из-за отсутствия графического адаптера факт нового визуального паритета не установлен. Не начинать с цветокоррекции.

Авторский вертикальный срез 40–60 м включает поворот улицы и два разных типа участков. У каждого дома реальная конструктивная логика: цоколь, карниз, оконный откос, створки, рамки, скрытые части кровли, водосток, балкон/решетки, инженерные трассы, фасад со двора. В основе реальные японские фото разных домов и деталей той эпохи, не геометрия или чужие ассеты Afterlight. Все размеры в метрах, текстуры из лицензированных сканов или оригинального authoring, единый масштаб UV и texel density. Сделать под ногами асфальт, мелкие ремонтные участки, пыль, камни, дренаж, узкую землю, следы износа с нормальным material response. Растения имеют видовые силуэты, ветки, листья, возраст, непрерывный переход земля/корни/трава и естественный просвет света; не только card foliage и однотипный куст. Не подменять дома плоскими фотографиями или неподвижным рендером.

## План следующей разработки

| Этап | Работа | Доказательство готовности |
|---|---|---|
| 0, сделан частично | exact baselines, модели/ресурсы, native cells, CPU resource pool, lighting contract | 20 unit tests; см. verification.json; проверены все GLB и native IDs, UI не заменён |
| 1, P0 | full source/build DAG: cell packages, native/imported materials, texture page dependencies, collision, light chart IDs, HLOD, horizon and terrain patches | пересборка из точного исходника, CRC/SHA, dependency completeness, no stale bakes, deterministic build; ни один видимый объект не пропадает при движении |
| 2, P0 | replacement renderer (WebGPU candidate), physically based daylight, AO policy, lightmaps / probes, stable shadows, optical pass, dynamic lighting / flashlight test, HDR | test scenes C++ vs raster same camera, exposure, linear radiance; shadow leakage/energy/normal/IOR tests; GPU compilation on hardware and WebGL2 fallback |
| 3, P0 | авторский 40–60 м near-field vertical slice со всеми нужными видами объектов и 360° окружением | минимум 12 фиксированных сравнительных точек, включая close-up и view-back, без дождя, тумана, DOF, heavy grading; сравнивать характеристики Afterlight, не повторять его локацию |
| 4, P1 | заменить весь связанный район, unique buildings/roads/gardens, не потерять поезд, взаимодействия, day/evening/night, коллизии и audio | маршрут 10–15 мин на всех режимах, непрерывная загрузка, все обязательные объекты, screenshot grid на каждом квартале, нет резких LOD/пустых концов карты |
| 5, P1 | reflection continuity, volumetric atmospheric effects по физической необходимости, emissive bounce/local lights, natural water only where appropriate, spatial field audio | каждый эффект имеет отдельный A/B, фотофизика, корректные преломления/цвет, дневной кадр не скрыт эффектами, прослушивание с hardware |
| 6, P2 | оптимизация, UI, настройки качества/камеры, управление, touch, QA and release | desktop RTX 3050 (цели ниже), второй desktop/iGPU, mobile capability probe, 10–15 мин без context loss/ошибок. Не выпускать неподтверждённый кандидат в production |

### Предварительные критерии приёмки (цели, не достигнутые метрики)

- 1080p, средний/высокий профиль: целевой 60 FPS на RTX 3050; 1% low ≥ 40 FPS, median frame ≤ 16.7 ms, p95 ≤ 25 ms. Сначала установить real hardware baseline, затем зафиксировать budget и допустимые trade-offs. Не использовать software rasterizer как доказательство.
- Cold start: цель до первого управляемого кадра ≤ 10–15 с при оговорённом канале (100 Mbps) и железе, memory residency separate for CPU/GPU; снять ttfb, transfer/decode/upload/compile times. Контроль 100% загрузки необходимых стартовых cells, других данных — по потребности.
- Ни одного скачка обязательного меша/материала/освещения на маршруте; сохранение coarse fallback до high-LOD ready, плавные переходы и prefetch. Сравнить кадры без streaming и со streaming по camera route.
- Дневное качество: одинаковые FOV, camera eye height, time and exposure; ближайшие поверхности на 0.5–3 м, средние 5–20 м, дальние 30+ м; физически правдоподобное стекло, тень и контакт. Проверять 360° и возврат, не выбранные красивейшие ракурсы. Визуальное сравнение Afterlight только после доступного адаптера.
- Lighting proof: контрольные diffuse receiver charts после каждого bake с median относительной ошибкой ≤ 3%, P90 ≤ 10% vs independent integrator на зафиксированной выборке; отдельно near-zero regions и highlights, не сравнивать только относительную ошибку. Порог относится к конкретному протоколу, не является оценкой всей реалистичности.
- Все режимы и профили имеют точные resource and input digests; нет устаревших physical fields. 10 мин ordinary Start/ходьбы и любое время суток без JS/GL/HTTP/context errors, shader compile failure, непредвиденных collisions.
- Audio: собственные или лицензированные фоновые записи, естественная смена акустики улицы и интерьера, отсутствие явного тайлового зацикливания; реалистичные шаги по материалам, дистанционный поезд, естественная тишина. Никакой встроенной музыки без прав.

## Что уже изменено в отдельной ветке

Замена формата каталога и resource pool, offline native partition, material equations/CPU reference и прототип WGSL. Они ещё **не связаны с реальным игровым рендером**. Catalog intentionally marked not streaming-ready: 48 м prefetch у рыночного входа планирует 140 моделей + 3 global, около 298.5 МиБ decoded, что уже превышает демонстрационный 96 МиБ budget. Значит, даже правильный cell index сам по себе проблему не решает; необходимы geometry/texture LOD, fine-grained asset grouping и culling-aware dependencies. На реальном R64b все 169 GLB последовательно прошли ResourcePool; peak управляемого decoded буфера 100 600 376 байт при budget 100 663 296. Это не FPS, реальная RSS, VRAM или доказательство одновременной резидентности нужного набора. Native partition сохранил все 406 979 canonical triangles в 315 пакетах с byte-identical vertex data и явным original triangle ID.

Файл verification.json фиксирует результаты воспроизводимых тестов. Новый physical renderer и redesigned scene остаются работой следующих этапов. Не объявлять старую карточку проекта обновлённой и не разрешать публикацию до приёмки.
