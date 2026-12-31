# GitHubEasy — حمّل أي أداة من GitHub إلى جوالك

[![Release](https://img.shields.io/github/v/release/AndroidLabAR/GitHubEasy)](https://github.com/AndroidLabAR/GitHubEasy/releases)
[![Stars](https://img.shields.io/github/stars/AndroidLabAR/GitHubEasy)](https://github.com/AndroidLabAR/GitHubEasy/stargazers)
[![Downloads](https://img.shields.io/github/downloads/AndroidLabAR/GitHubEasy/total)](https://github.com/AndroidLabAR/GitHubEasy/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**رابط GitHub واحد. يثبّت على طول، ويعطيك الزبدة.**

> حمّل أي أداة من GitHub إلى جوالك وثبّتها برابط واحد.
> Paste a GitHub link — it downloads the tool to your phone, installs everything, and gives you the bottom line.
> 粘贴 GitHub 链接，即可将工具下载到手机、安装一切，并给出要点。
> Cole um link do GitHub: ele baixa a ferramenta no seu celular, instala tudo e entrega o essencial.

تعبت كل مرة تفتح README وتدوّر طريقة التثبيت وتسأل؟ هذا المثبّت يسويها عنك على Termux:
تعطيه رابط المشروع، فينزّله، يختصر لك وش هو وكيف يشتغل، يثبّت كل شيء بموافقة وحدة،
ويختم بـ«خلصت كل حاجة. المشروع جاهز.»

[English README](README_EN.md)

## البداية في دقيقة

```bash
pkg update && pkg install python unzip ca-certificates
unzip abu_saad_installer_v1.3.zip
cd abu_saad_installer
python abu_saad.py --setup-arabic
python abu_saad.py https://github.com/psf/requests
```

اكتب `YES` مرة وحدة عند خطة التثبيت، وهو يخلّص الباقي.
تبغاه بدون ما يسألك أبدًا؟ `--yes`. تبغاه يعرض تشغيل المشروع بعد التثبيت؟ هذا هو الافتراضي.

## وش يسوي بالضبط؟

1. ينزّل مصدر المشروع من GitHub بأمان: حدود حجم، فحص مسارات، تخطي الروابط الرمزية، بصمة SHA-256.
2. يقرأ README وملفات المشروع ويعطيك **الزبدة** بسطور قصيرة: وش هو، وش نوعه، وين انحفظ،
   كيف يثبّت، وكيف يشتغل. والزبدة الكاملة بأوامر README تنحفظ في `ABU-SAAD-SUMMARY.md` داخل المشروع.
3. يثبّت كل الاعتماديات المكتشفة بموافقة وحدة — وحتى الأدوات الناقصة عندك يثبّتها من Termux.
4. يتحقق بعد التثبيت، يعرض تشغيل المشروع، ويقول لك: خلصت كل حاجة.

يدعم: Python (مع عزل `.venv` اختياري)، Node.js، PHP/Composer، Go، Rust، Ruby،
Dart/Flutter، Elixir، Java/Maven، و.NET. وملفات APK تنزّل فقط ولا تثبّت تلقائيًا أبدًا.

## أوامر مفيدة

```bash
python abu_saad.py --search "termux tools"          # بحث في GitHub
python abu_saad.py --inspect <رابط>                 # فحص بدون تنزيل
python abu_saad.py --ref v1.2.3 <رابط>              # فرع/وسم/كوميت محدد
python abu_saad.py --release --release-tag v1.2.3 <رابط>
python abu_saad.py --list                           # مشاريعك المنزلة
python abu_saad.py --update <اسم>                   # تحديث مشروع
python abu_saad.py --remove <اسم>                   # حذف مشروع
python abu_saad.py --manual <رابط>                  # الطريقة القديمة: اختر كل خطوة بنفسك
python abu_saad.py --check                          # فحص بيئة Termux
```

المستودعات الخاصة: عيّن `GITHUB_TOKEN` في البيئة فقط، ولا تلصقه في المثبّت أبدًا.
التوكن يُرسل لـGitHub فقط ويُحذف عند التحويل لأي مضيف آخر.

## الأمان

- ما يشغّل كود أي مشروع تلقائيًا؛ التثبيت والتشغيل بموافقتك الصريحة.
- بعض مديري الحزم (pip وnpm وComposer) ممكن يشغّلون كود بناء — المثبّت يحذّرك ويعرض السكربتات قبل الموافقة.
- فك الأرشيف يمنع الخروج من مجلد الوجهة ويتخطى الروابط الرمزية، مع حدود عدد وحجم.
- التنزيلات تُستأنف عند الانقطاع وتُتحقق ببصمة SHA-256، وتقدر تفرض بصمة متوقعة بـ`--sha256`.

## الاختبارات

```bash
python -m unittest -v
```

18 اختبارًا تغطي تحليل الروابط، أمان الأرشيف، الاستئناف، البصمة، الزبدة، وإدارة المشاريع.

## الترخيص

MIT — استخدمه وعدّله ووزّعه بحرية.

صُنع بواسطة **أبو سعد** — تابع جديد المشروع وأدوات أندرويد وTermux على X: [@AndroidLabAR](https://x.com/AndroidLabAR)

---

إذا فادك المشروع، عطنا نجمة ⭐ على GitHub — تساعد ناس أكثر يلقونه.
If it helped you, star the repo ⭐ — it helps more people find it.
