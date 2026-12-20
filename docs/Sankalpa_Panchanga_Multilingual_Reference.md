# Saṅkalpa and Pañcāṅga — multilingual terminology reference

**Project:** Vadhiyar Calendar / Vākya Pañcāṅga
**Version:** 1.0 (reviewed reference; ritual-profile confirmation pending)
**Date:** 2026-12-20
**Encoding:** UTF-8, Unicode NFC
**Scope:** South Indian Saṅkalpa, with emphasis on Tamil solar-calendar practice and Telugu Pañcāṅga terminology.

## 0. Acceptance criteria

| ID | Acceptance criterion | Target |
|---|---|---|
| AC-01 | Complete categories | Exactly 184 indexed entries across ten categories; 30 tithi positions and 11 distinct karaṇa names. |
| AC-02 | Four scripts/languages | Nonempty IAST (English-readable Sanskrit), Devanagari, Telugu and Tamil names for every entry. |
| AC-03 | Saṅkalpa usage | Names distinct from inflected or compound ritual expressions; four script-specific recitation fields; correct case, gender, compound stems and dental/retroflex distinctions. |
| AC-04 | Calendrical order | Years Prabhava→Akṣaya; solar months Meṣa→Mīna; tithis waxing then waning; nakṣatras and nitya yogas in computational order; karaṇas classified. |
| AC-05 | Orthography | IAST with diacritics; Sanskrit spelling and localized Tamil/Telugu usage distinguished. |
| AC-06 | Traceability | Sources cited by ID, conflicts and uncertain variants identified, no invented date computation. |
| AC-07 | Application compatibility | UTF-8/NFC, stable IDs, consistent ten-column tables, category sequence and deterministic indexing. |
| AC-08 | Separate review | Mechanical validation plus linguistic and source review; remaining limitations disclosed. |

### Counts

| Section | Category | Entries |
|---|---|---:|
| 1 | Saṃvatsara (year) | 60 |
| 2 | Ayana (half-year) | 2 |
| 3 | Ṛtu (season) | 6 |
| 4 | Saura māsa (solar month) | 12 |
| 5 | Pakṣa (fortnight) | 2 |
| 6 | Tithi (lunar day position) | 30 |
| 7 | Vāsara (weekday) | 7 |
| 8 | Nakṣatra (lunar mansion) | 27 |
| 9 | Nitya yoga | 27 |
| 10 | Karaṇa (half-tithi name) | 11 |
| **Total** | | **184** |

## How to use this reference

- The **IAST name** and **Sanskrit name** are the selected reference labels, usually lexical names/stems, not necessarily nominative singular forms. They refer to the same ordinal.
- **Telugu name** and **Tamil name** are regional calendar labels. They need not be direct transliterations. For example, Meṣa maps to சித்திரை; Ārdrā maps to திருவாதிரை. Telugu normally displays lunar-month names; the Telugu solar-month labels here are zodiac/solar sign names.
- The four **Saṅkalpa** columns give the corresponding ritual phrase. The Sanskrit and IAST columns are the grammatical reference; the Telugu and Tamil recitation columns are practical readings in the respective scripts. They may deliberately use a regionally established equivalent, not identical Sanskrit phonemes. Tamil cannot distinguish every Sanskrit consonant using its ordinary script. Do not back-transliterate Tamil spelling to reconstruct Sanskrit.
- The Tamil recitation column uses ordinary Tamil plus established Grantha-derived characters (ஜ, ஷ, ஸ, ஹ, க்ஷ, ஸ்ரீ) rather than scholarly superscript consonant notation. This is a usability choice; it is not a Vedic phonetic or accent notation.
- Hyphens, spaces and capitalization in IAST identify component boundaries. Forms in Devanagari and the regional scripts may be displayed at word boundaries; connected recitation can apply external sandhi. Do not automatically sandhi across arbitrary stored fields. In a name compound, an unchanged lexical label is not an independently declined adjective.
- The default year profile uses a South Indian ritual list [S1], with selected common variants; regional labels are intentionally not forced into literal transliteration. The yoga profile is the widespread 27-member list, with Tamil-specific exceptions explicitly marked [S4, S5, S6]. Confirm the family or priest's preferred variant before a production liturgical release.
- Notes are not additional records. A tithi name occurs in both pakṣas by design; its ID is unique. Year 1 and yoga 24 share a label with other categories, not an identifier.
- This is a terminology reference, not an astronomical ephemeris and not a complete Saṅkalpa procedure. Calendar engines must separately determine time, place, sunrise, ritual-specific date selection, year turnover, and Vākya versus dṛk calculation rules.

## 1. Saṃvatsara — cyclic years

**संवत्सर · సంవత్సరము · ஸம்வத்ஸரம்**

Order starts with Prabhava. The South Indian solar year changes at Meṣa ingress according to Tamil calendar rules, while Telugu lunar-year practice changes at Ugādi. The ordinal is not an absolute Gregorian-year identifier. Sources: [S1, S2, S3, S5, S6, S8].

| ID | IAST name | Sanskrit name | Telugu name | Tamil name | Saṅkalpa IAST | Saṅkalpa Sanskrit | Saṅkalpa Telugu | Saṅkalpa Tamil | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| year-01 | Prabhava | प्रभव | ప్రభవ | பிரபவ | Prabhava nāma saṃvatsare | प्रभव नाम संवत्सरे | ప్రభవ నామ సంవత్సరే | பிரபவ நாம ஸம்வத்ஸரே | — |
| year-02 | Vibhava | विभव | విభవ | விபவ | Vibhava nāma saṃvatsare | विभव नाम संवत्सरे | విభవ నామ సంవత్సరే | விபவ நாம ஸம்வத்ஸரே | — |
| year-03 | Śukla | शुक्ल | శుక్ల | சுக்ல | Śukla nāma saṃvatsare | शुक्ल नाम संवत्सरे | శుక్ల నామ సంవత్సరే | சுக்ல நாம ஸம்வத்ஸரே | — |
| year-04 | Pramodūta | प्रमोदूत | ప్రమోదూత | பிரமோதூத | Pramodūta nāma saṃvatsare | प्रमोदूत नाम संवत्सरे | ప్రమోదూత నామ సంవత్సరే | பிரமோதூத நாம ஸம்வத்ஸரே | Pramoda / Pramodyūta also attested; ritual table uses Pramodūta. |
| year-05 | Prajotpatti | प्रजोत्पत्ति | ప్రజోత్పత్తి | பிரஜோற்பத்தி | Prajotpatti nāma saṃvatsare | प्रजोत्पत्ति नाम संवत्सरे | ప్రజోత్పత్తి నామ సంవత్సరే | பிரஜோற்பத்தி நாம ஸம்வத்ஸரே | Prajāpati is an alternate calendar name. |
| year-06 | Āṅgīrasa | आङ्गीरस | ఆంగీరస | ஆங்கீரச | Āṅgīrasa nāma saṃvatsare | आङ्गीरस नाम संवत्सरे | ఆంగీరస నామ సంవత్సరే | ஆங்கீரச நாம ஸம்வத்ஸரே | Āṅgirasa / Aṅgirasa also occur; Telugu and Tamil conventional forms. |
| year-07 | Śrīmukha | श्रीमुख | శ్రీముఖ | ஸ்ரீமுக | Śrīmukha nāma saṃvatsare | श्रीमुख नाम संवत्सरे | శ్రీముఖ నామ సంవత్సరే | ஸ்ரீமுக நாம ஸம்வத்ஸரே | — |
| year-08 | Bhava | भव | భావ | பவ | Bhava nāma saṃvatsare | भव नाम संवत्सरे | భావ నామ సంవత్సరే | பவ நாம ஸம்வத்ஸரே | Bhāva (भाव) in Telugu and other lists; Bhava in [S1]. |
| year-09 | Yuva | युव | యువ | யுவ | Yuva nāma saṃvatsare | युव नाम संवत्सरे | యువ నామ సంవత్సరే | யுவ நாம ஸம்வத்ஸரே | — |
| year-10 | Dhātu | धातु | ధాత | தாது | Dhātu nāma saṃvatsare | धातु नाम संवत्सरे | ధాత నామ సంవత్సరే | தாது நாம ஸம்வத்ஸரே | Dhātā (धाता), Dhātri (धात्रि); Telugu uses Dhāta. |
| year-11 | Īśvara | ईश्वर | ఈశ్వర | ஈஸ்வர | Īśvara nāma saṃvatsare | ईश्वर नाम संवत्सरे | ఈశ్వర నామ సంవత్సరే | ஈஸ்வர நாம ஸம்வத்ஸரே | — |
| year-12 | Bahudhānya | बहुधान्य | బహుధాన్య | வெகுதானிய | Bahudhānya nāma saṃvatsare | बहुधान्य नाम संवत्सरे | బహుధాన్య నామ సంవత్సరే | வெகுதானிய நாம ஸம்வத்ஸரே | — |
| year-13 | Pramādi | प्रमादि | ప్రమాది | பிரமாதி | Pramādi nāma saṃvatsare | प्रमादि नाम संवत्सरे | ప్రమాది నామ సంవత్సరే | பிரமாதி நாம ஸம்வத்ஸரே | Pramāthi (प्रमाथि) in [S1]; Pramādi is the regional choice here. |
| year-14 | Vikrama | विक्रम | విక్రమ | விக்கிரம | Vikrama nāma saṃvatsare | विक्रम नाम संवत्सरे | విక్రమ నామ సంవత్సరే | விக்கிரம நாம ஸம்வத்ஸரே | — |
| year-15 | Viṣu | विषु | వృష | விஷு | Viṣu nāma saṃvatsare | विषु नाम संवत्सरे | వృష నామ సంవత్సరే | விஷு நாம ஸம்வத்ஸரே | Vṛṣa (वृष) is the Telugu/common variant. Viṣu is attested in Tamil ritual [S1, S3]. |
| year-16 | Citrabhānu | चित्रभानु | చిత్రభాను | சித்திரபானு | Citrabhānu nāma saṃvatsare | चित्रभानु नाम संवत्सरे | చిత్రభాను నామ సంవత్సరే | சித்திரபானு நாம ஸம்வத்ஸரே | — |
| year-17 | Svabhānu | स्वभानु | స్వభాను | சுபானு | Svabhānu nāma saṃvatsare | स्वभानु नाम संवत्सरे | స్వభాను నామ సంవత్సరే | சுபானு நாம ஸம்வத்ஸரே | Subhānu (सुभानु) is the Tamil regional form. |
| year-18 | Tāraṇa | तारण | తారణ | தாரண | Tāraṇa nāma saṃvatsare | तारण नाम संवत्सरे | తారణ నామ సంవత్సరే | தாரண நாம ஸம்வத்ஸரே | — |
| year-19 | Pārthiva | पार्थिव | పార్థివ | பார்த்திப | Pārthiva nāma saṃvatsare | पार्थिव नाम संवत्सरे | పార్థివ నామ సంవత్సరే | பார்த்திப நாம ஸம்வத்ஸரே | — |
| year-20 | Vyaya | व्यय | వ్యయ | விய | Vyaya nāma saṃvatsare | व्यय नाम संवत्सरे | వ్యయ నామ సంవత్సరే | விய நாம ஸம்வத்ஸரே | — |
| year-21 | Sarvajit | सर्वजित् | సర్వజిత్తు | சர்வஜித் | Sarvajit nāma saṃvatsare | सर्वजित् नाम संवत्सरे | సర్వజిత్ నామ సంవత్సరే | சர்வஜித் நாம ஸம்வத்ஸரே | Telugu display Sarvajittu; recitation uses Sarvajit. |
| year-22 | Sarvadhāri | सर्वधारि | సర్వధారి | சர்வதாரி | Sarvadhāri nāma saṃvatsare | सर्वधारि नाम संवत्सरे | సర్వధారి నామ సంవత్సరే | சர்வதாரி நாம ஸம்வத்ஸரே | Sarvadhārī also occurs. |
| year-23 | Virodhi | विरोधि | విరోధి | விரோதி | Virodhi nāma saṃvatsare | विरोधि नाम संवत्सरे | విరోధి నామ సంవత్సరే | விரோதி நாம ஸம்வத்ஸரே | Virodhī also occurs. |
| year-24 | Vikṛti | विकृति | వికృతి | விக்ருதி | Vikṛti nāma saṃvatsare | विकृति नाम संवत्सरे | వికృతి నామ సంవత్సరే | விக்ருதி நாம ஸம்வத்ஸரே | Vikṛta also occurs in [S2]. |
| year-25 | Khara | खर | ఖర | கர | Khara nāma saṃvatsare | खर नाम संवत्सरे | ఖర నామ సంవత్సరే | கர நாம ஸம்வத்ஸரே | — |
| year-26 | Nandana | नन्दन | నందన | நந்தன | Nandana nāma saṃvatsare | नन्दन नाम संवत्सरे | నందన నామ సంవత్సరే | நந்தன நாம ஸம்வத்ஸரே | — |
| year-27 | Vijaya | विजय | విజయ | விஜய | Vijaya nāma saṃvatsare | विजय नाम संवत्सरे | విజయ నామ సంవత్సరే | விஜய நாம ஸம்வத்ஸரே | — |
| year-28 | Jaya | जय | జయ | ஜய | Jaya nāma saṃvatsare | जय नाम संवत्सरे | జయ నామ సంవత్సరే | ஜய நாம ஸம்வத்ஸரே | — |
| year-29 | Manmatha | मन्मथ | మన్మథ | மன்மத | Manmatha nāma saṃvatsare | मन्मथ नाम संवत्सरे | మన్మథ నామ సంవత్సరే | மன்மத நாம ஸம்வத்ஸரே | — |
| year-30 | Durmukhi | दुर्मुखि | దుర్ముఖి | துர்முகி | Durmukhi nāma saṃvatsare | दुर्मुखि नाम संवत्सरे | దుర్ముఖి నామ సంవత్సరే | துர்முகி நாம ஸம்வத்ஸரே | Durmukha also occurs. |
| year-31 | Hevilambi | हेविलम्बि | హేవిళంబి | ஹேவிளம்பி | Hevilambi nāma saṃvatsare | हेविलम्बि नाम संवत्सरे | హేవిళంబి నామ సంవత్సరే | ஹேவிளம்பி நாம ஸம்வத்ஸரே | Hemilambi (हेमिलम्बि), Hemalambi (हेमलम्बि), Hevilambi; same index. |
| year-32 | Vilambi | विलम्बि | విళంబి | விளம்பி | Vilambi nāma saṃvatsare | विलम्बि नाम संवत्सरे | విళంబి నామ సంవత్సరే | விளம்பி நாம ஸம்வத்ஸரே | Viḷambi in regional pronunciation. |
| year-33 | Vikāri | विकारि | వికారి | விகாரி | Vikāri nāma saṃvatsare | विकारि नाम संवत्सरे | వికారి నామ సంవత్సరే | விகாரி நாம ஸம்வத்ஸரே | — |
| year-34 | Śārvari | शार्वरि | శార్వరి | சார்வரி | Śārvari nāma saṃvatsare | शार्वरि नाम संवत्सरे | శార్వరి నామ సంవత్సరే | சார்வரி நாம ஸம்வத்ஸரே | Śarvarī and Śārvarī also occur. |
| year-35 | Plava | प्लव | ప్లవ | பிலவ | Plava nāma saṃvatsare | प्लव नाम संवत्सरे | ప్లవ నామ సంవత్సరే | பிலவ நாம ஸம்வத்ஸரே | — |
| year-36 | Śubhakṛt | शुभकृत् | శుభకృత్ | சுபகிருது | Śubhakṛt nāma saṃvatsare | शुभकृत् नाम संवत्सरे | శుభకృత్ నామ సంవత్సరే | சுபக்ருத் நாம ஸம்வத்ஸரே | Do not change kṛt into a separate year; Tamil display adds a vowel. |
| year-37 | Śobhakṛt | शोभकृत् | శోభకృత్ | சோபகிருது | Śobhakṛt nāma saṃvatsare | शोभकृत् नाम संवत्सरे | శోభకృత్ నామ సంవత్సరే | சோபக்ருத் நாம ஸம்வத்ஸரே | Śobhaya in [S2]; Śobhakṛt used in [S1] and South India. |
| year-38 | Krodhi | क्रोधि | క్రోధి | குரோதி | Krodhi nāma saṃvatsare | क्रोधि नाम संवत्सरे | క్రోధి నామ సంవత్సరే | குரோதி நாம ஸம்வத்ஸரே | — |
| year-39 | Viśvāvasu | विश्वावसु | విశ్వావసు | விசுவாவசு | Viśvāvasu nāma saṃvatsare | विश्वावसु नाम संवत्सरे | విశ్వావసు నామ సంవత్సరే | விசுவாவசு நாம ஸம்வத்ஸரே | — |
| year-40 | Parābhava | पराभव | పరాభవ | பராபவ | Parābhava nāma saṃvatsare | पराभव नाम संवत्सरे | పరాభవ నామ సంవత్సరే | பராபவ நாம ஸம்வத்ஸரே | Long ā after r: Parābhava; not Parabhava in strict IAST. |
| year-41 | Plavaṅga | प्लवङ्ग | ప్లవంగ | பிலவங்க | Plavaṅga nāma saṃvatsare | प्लवङ्ग नाम संवत्सरे | ప్లవంగ నామ సంవత్సరే | பிலவங்க நாம ஸம்வத்ஸரே | — |
| year-42 | Kīlaka | कीलक | కీలక | கீலக | Kīlaka nāma saṃvatsare | कीलक नाम संवत्सरे | కీలక నామ సంవత్సరే | கீலக நாம ஸம்வத்ஸரே | — |
| year-43 | Saumya | सौम्य | సౌమ్య | சௌமிய | Saumya nāma saṃvatsare | सौम्य नाम संवत्सरे | సౌమ్య నామ సంవత్సరే | சௌமிய நாம ஸம்வத்ஸரே | — |
| year-44 | Sādhāraṇa | साधारण | సాధారణ | சாதாரண | Sādhāraṇa nāma saṃvatsare | साधारण नाम संवत्सरे | సాధారణ నామ సంవత్సరే | சாதாரண நாம ஸம்வத்ஸரே | — |
| year-45 | Virodhikṛt | विरोधिकृत् | విరోధికృత్ | விரோதிகிருது | Virodhikṛt nāma saṃvatsare | विरोधिकृत् नाम संवत्सरे | విరోధికృత్ నామ సంవత్సరే | விரோதிக்ருத் நாம ஸம்வத்ஸரே | Virodhakṛt / Virodhakṛta in other lists. |
| year-46 | Paridhāvi | परिधावि | పరీధావి | பரிதாபி | Paridhāvi nāma saṃvatsare | परिधावि नाम संवत्सरे | పరీధావి నామ సంవత్సరే | பரிதாபி நாம ஸம்வத்ஸரே | Parīdhāvi (परीधावि) in [S1]; Tamil Paritāpi (பரிதாபி). |
| year-47 | Pramādīca | प्रमादीच | ప్రమాదీచ | பிரமாதீச | Pramādīca nāma saṃvatsare | प्रमादीच नाम संवत्सरे | ప్రమాదీచ నామ సంవత్సరే | பிரமாதீச நாம ஸம்வத்ஸரே | Pramādi and Tamil Pramādīśa (प्रमादीश) also occur; not an extra year. |
| year-48 | Ānanda | आनन्द | ఆనంద | ஆனந்த | Ānanda nāma saṃvatsare | आनन्द नाम संवत्सरे | ఆనంద నామ సంవత్సరే | ஆனந்த நாம ஸம்வத்ஸரே | — |
| year-49 | Rākṣasa | राक्षस | రాక్షస | ராக்ஷஸ | Rākṣasa nāma saṃvatsare | राक्षस नाम संवत्सरे | రాక్షస నామ సంవత్సరే | ராக்ஷஸ நாம ஸம்வத்ஸரே | — |
| year-50 | Nala | नल | నల | நள | Nala nāma saṃvatsare | नल नाम संवत्सरे | నల నామ సంవత్సరే | நள நாம ஸம்வத்ஸரே | Naḷa (नळ) in [S1]; Anala in [S2]; Nala is the selected Sanskrit form. |
| year-51 | Piṅgala | पिङ्गल | పింగళ | பிங்கள | Piṅgala nāma saṃvatsare | पिङ्गल नाम संवत्सरे | పింగళ నామ సంవత్సరే | பிங்கள நாம ஸம்வத்ஸரே | Piṅgaḷa in regional usage; Sanskrit Piṅgala. |
| year-52 | Kālayukti | कालयुक्ति | కాళయుక్తి | காளயுக்தி | Kālayukti nāma saṃvatsare | कालयुक्ति नाम संवत्सरे | కాళయుక్తి నామ సంవత్సరే | காளயுக்தி நாம ஸம்வத்ஸரே | Kālayukta in [S2]; Kāḷayukti in regional usage. |
| year-53 | Siddhārthi | सिद्धार्थि | సిద్ధార్థి | சித்தார்த்தி | Siddhārthi nāma saṃvatsare | सिद्धार्थि नाम संवत्सरे | సిద్ధార్థి నామ సంవత్సరే | சித்தார்த்தி நாம ஸம்வத்ஸரே | — |
| year-54 | Raudri | रौद्रि | రౌద్రి | ரௌத்திரி | Raudri nāma saṃvatsare | रौद्रि नाम संवत्सरे | రౌద్రి నామ సంవత్సరే | ரௌத்திரி நாம ஸம்வத்ஸரே | Raudra also occurs. |
| year-55 | Durmati | दुर्मति | దుర్మతి | துன்மதி | Durmati nāma saṃvatsare | दुर्मति नाम संवत्सरे | దుర్మతి నామ సంవత్సరే | துன்மதி நாம ஸம்வத்ஸரே | — |
| year-56 | Dundubhi | दुन्दुभि | దుందుభి | துந்துபி | Dundubhi nāma saṃvatsare | दुन्दुभि नाम संवत्सरे | దుందుభి నామ సంవత్సరే | துந்துபி நாம ஸம்வத்ஸரே | — |
| year-57 | Rudhirodgāri | रुधिरोद्गारि | రుధిరోద్గారి | ருத்ரோக்காரி | Rudhirodgāri nāma saṃvatsare | रुधिरोद्गारि नाम संवत्सरे | రుధిరోద్గారి నామ సంవత్సరే | ருத்ரோக்காரி நாம ஸம்வத்ஸரே | Rudhirodgāri is the Sanskrit form; Tamil ருத்ரோக்காரி is attested in [S3]; ருத்ரகாரி appears in [S6]. |
| year-58 | Raktākṣi | रक्ताक्षि | రక్తాక్షి | ரக்தாக்ஷி | Raktākṣi nāma saṃvatsare | रक्ताक्षि नाम संवत्सरे | రక్తాక్షి నామ సంవత్సరే | ரக்தாக்ஷி நாம ஸம்வத்ஸரே | Raktākṣa also occurs; Raktākṣi selected. |
| year-59 | Krodhana | क्रोधन | క్రోధన | குரோதன | Krodhana nāma saṃvatsare | क्रोधन नाम संवत्सरे | క్రోధన నామ సంవత్సరే | குரோதன நாம ஸம்வத்ஸரே | — |
| year-60 | Akṣaya | अक्षय | అక్షయ | அக்ஷய | Akṣaya nāma saṃvatsare | अक्षय नाम संवत्सरे | అక్షయ నామ సంవత్సరే | அக்ஷய நாம ஸம்வத்ஸரே | Kṣaya (क्षय) in some Tamil lists; Akṣaya in [S1, S3]. |

## 2. Ayana — solar half-years

**अयन · ఆయనం · அயனம்**

The specified mapping is the traditional sidereal solar calendar convention, not the actual tropical solstice interval. Note उत्तरायणे (retroflex ण) but दक्षिणायने (dental न in ayana). Sources: [S1, S3, S4].

| ID | IAST name | Sanskrit name | Telugu name | Tamil name | Saṅkalpa IAST | Saṅkalpa Sanskrit | Saṅkalpa Telugu | Saṅkalpa Tamil | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ayana-01 | Uttarāyaṇa | उत्तरायण | ఉత్తరాయణం | உத்தராயணம் | Uttarāyaṇe | उत्तरायणे | ఉత్తరాయణే | உத்தராயணே | Traditional nirayaṇa solar Makara to Mithuna (தை–ஆனி). |
| ayana-02 | Dakṣiṇāyana | दक्षिणायन | దక్షిణాయనం | தக்ஷிணாயனம் | Dakṣiṇāyane | दक्षिणायने | దక్షిణాయనే | தக்ஷிணாயனே | Traditional nirayaṇa solar Karkaṭaka to Dhanus (ஆடி–மார்கழி). |

## 3. Ṛtu — seasons

**ऋतु · ఋతువు · ருது**

Use these six solar season pairs for the selected Tamil solar Saṅkalpa profile. Lunar seasons and other śākhā/smṛti conventions can have different boundaries. Fully joined compounds include वसन्तर्तौ (vasantartau), ग्रीष्मर्तौ (grīṣmartau), वर्षर्तौ (varṣartau), शरदृतौ (śaradṛtau), हेमन्तर्तौ (hemantartau), शिशिरर्तौ (śiśirartau). The table keeps the customary name + ṛtau construction separately. Sources: [S1, S3, S4].

| ID | IAST name | Sanskrit name | Telugu name | Tamil name | Saṅkalpa IAST | Saṅkalpa Sanskrit | Saṅkalpa Telugu | Saṅkalpa Tamil | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ritu-01 | Vasanta | वसन्त | వసంతం | வஸந்தம் | Vasanta ṛtau | वसन्त ऋतौ | వసంత ఋతౌ | வஸந்த ருதௌ | Solar Meṣa–Vṛṣabha; Tamil சித்திரை–வைகாசி. |
| ritu-02 | Grīṣma | ग्रीष्म | గ్రీష్మం | க்ரீஷ்மம் | Grīṣma ṛtau | ग्रीष्म ऋतौ | గ్రీష్మ ఋతౌ | க்ரீஷ்ம ருதௌ | Solar Mithuna–Karkaṭaka; Tamil ஆனி–ஆடி. |
| ritu-03 | Varṣā | वर्षा | వర్షా | வர்ஷா | Varṣā ṛtau | वर्षा ऋतौ | వర్షా ఋతౌ | வர்ஷா ருதௌ | Solar Siṃha–Kanyā; Tamil ஆவணி–புரட்டாசி. |
| ritu-04 | Śarad | शरद् | శరద్ | சரத் | Śarad ṛtau | शरद् ऋतौ | శరద్ ఋతౌ | சரத் ருதௌ | Solar Tulā–Vṛścika; Tamil ஐப்பசி–கார்த்திகை. |
| ritu-05 | Hemanta | हेमन्त | హేమంతం | ஹேமந்தம் | Hemanta ṛtau | हेमन्त ऋतौ | హేమంత ఋతౌ | ஹேமந்த ருதௌ | Solar Dhanus–Makara; Tamil மார்கழி–தை. |
| ritu-06 | Śiśira | शिशिर | శిశిరం | சிசிரம் | Śiśira ṛtau | शिशिर ऋतौ | శిశిర ఋతౌ | சிசிர ருதௌ | Solar Kumbha–Mīna; Tamil மாசி–பங்குனி. |

## 4. Saura māsa — solar months

**सौरमास · సౌరమాసం · சௌர மாதம்**

Order follows the 12 sidereal solar signs. These names are not interchangeable with lunar Caitra, Vaiśākha, etc. Tamil calendar month names are shown directly and the ritual columns use Sanskrit solar sign names. Source: [S1, S2, S3, S5, S6].

| ID | IAST name | Sanskrit name | Telugu name | Tamil name | Saṅkalpa IAST | Saṅkalpa Sanskrit | Saṅkalpa Telugu | Saṅkalpa Tamil | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| solar_month-01 | Meṣa | मेष | మేషం | சித்திரை | Meṣa-māse | मेषमासे | మేష మాసే | மேஷ மாஸே | — |
| solar_month-02 | Vṛṣabha | वृषभ | వృషభం | வைகாசி | Vṛṣabha-māse | वृषभमासे | వృషభ మాసే | ரிஷப மாஸே | Tamil ritual R̥ṣabha (ரிஷப) is customary; Sanskrit Vṛṣabha. |
| solar_month-03 | Mithuna | मिथुन | మిథునం | ஆனி | Mithuna-māse | मिथुनमासे | మిథున మాసే | மிதுன மாஸே | — |
| solar_month-04 | Karkaṭaka | कर्कटक | కర్కాటకం | ஆடி | Karkaṭaka-māse | कर्कटकमासे | కర్కటక మాసే | கடக மாஸே | Karka and Karkaṭa are alternate names; Tamil Kaṭaka (கடக). |
| solar_month-05 | Siṃha | सिंह | సింహం | ஆவணி | Siṃha-māse | सिंहमासे | సింహ మాసే | ஸிம்ஹ மாஸே | — |
| solar_month-06 | Kanyā | कन्या | కన్య | புரட்டாசி | Kanyā-māse | कन्यामासे | కన్యా మాసే | கன்யா மாஸே | — |
| solar_month-07 | Tulā | तुला | తుల | ஐப்பசி | Tulā-māse | तुलामासे | తులా మాసే | துலா மாஸே | — |
| solar_month-08 | Vṛścika | वृश्चिक | వృశ్చికం | கார்த்திகை | Vṛścika-māse | वृश्चिकमासे | వృశ్చిక మాసే | விருச்சிக மாஸே | — |
| solar_month-09 | Dhanus | धनुस् | ధనుస్సు | மார்கழி | Dhanur-māse | धनुर्मासे | ధనుర్మాసే | தனுர்மாஸே | Dhanuḥ (धनुः) as standalone nominative; Cāpa (चाप) as alias [S1]. Dhanur- before māsa. |
| solar_month-10 | Makara | मकर | మకరం | தை | Makara-māse | मकरमासे | మకర మాసే | மகர மாஸே | — |
| solar_month-11 | Kumbha | कुम्भ | కుంభం | மாசி | Kumbha-māse | कुम्भमासे | కుంభ మాసే | கும்ப மாஸே | — |
| solar_month-12 | Mīna | मीन | మీనం | பங்குனி | Mīna-māse | मीनमासे | మీన మాసే | மீன மாஸே | — |

## 5. Pakṣa — lunar fortnights

**पक्ष · పక్షం · பக்ஷம்**

The waxing half starts after new moon and ends at full moon. The waning half ends at new moon. Sources: [S2, S3, S4, S5, S6].

| ID | IAST name | Sanskrit name | Telugu name | Tamil name | Saṅkalpa IAST | Saṅkalpa Sanskrit | Saṅkalpa Telugu | Saṅkalpa Tamil | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| paksha-01 | Śukla | शुक्ल | శుక్ల పక్షం | சுக்ல பக்ஷம் | Śukla-pakṣe | शुक्लपक्षे | శుక్ల పక్షే | சுக்ல பக்ஷே | Waxing; bright half; Telugu శుద్ధ పక్షం; Tamil வளர்பிறை / பூர்வபக்ஷம். |
| paksha-02 | Kṛṣṇa | कृष्ण | కృష్ణ పక్షం | கிருஷ்ண பக்ஷம் | Kṛṣṇa-pakṣe | कृष्णपक्षे | కృష్ణ పక్షే | க்ருஷ்ண பக்ஷே | Waning; dark half; Telugu బహుళ పక్షం; Tamil தேய்பிறை / அபரபக்ஷம். |

## 6. Tithi — lunar days

**तिथि · తిథి · திதி**

One row per 12° step of elongation, in amānta phase order; rows 01–15 are Śukla, 16–30 Kṛṣṇa. The phase names repeat deliberately. The ritual phrase is the feminine locative followed by tithau; prefix the corresponding pakṣa phrase once. Source: [S1, S3, S4, S5, S6, S9].

| ID | IAST name | Sanskrit name | Telugu name | Tamil name | Saṅkalpa IAST | Saṅkalpa Sanskrit | Saṅkalpa Telugu | Saṅkalpa Tamil | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| tithi-01 | Prathamā | प्रथमा | పాడ్యమి | பிரதமை | Prathamāyām tithau | प्रथमायाम् तिथौ | ప్రథమాయామ్ తిథౌ | ப்ரதமாயாம் திதௌ | Śukla 1; Pratipad (प्रतिपद्), Pratipadā (प्रतिपदा) also used. See grammar notes. |
| tithi-02 | Dvitīyā | द्वितीया | విదియ | துவிதியை | Dvitīyāyām tithau | द्वितीयायाम् तिथौ | ద్వితీయాయామ్ తిథౌ | த்விதீயாயாம் திதௌ | Śukla 2 |
| tithi-03 | Tṛtīyā | तृतीया | తదియ | திருதியை | Tṛtīyāyām tithau | तृतीयायाम् तिथौ | తృతీయాయామ్ తిథౌ | த்ருதீயாயாம் திதௌ | Śukla 3 |
| tithi-04 | Caturthī | चतुर्थी | చవితి | சதுர்த்தி | Caturthyām tithau | चतुर्थ्याम् तिथौ | చతుర్థ్యామ్ తిథౌ | சதுர்த்யாம் திதௌ | Śukla 4 |
| tithi-05 | Pañcamī | पञ्चमी | పంచమి | பஞ்சமி | Pañcamyām tithau | पञ्चम्याम् तिथौ | పంచమ్యామ్ తిథౌ | பஞ்சம்யாம் திதௌ | Śukla 5 |
| tithi-06 | Ṣaṣṭhī | षष्ठी | షష్ఠి | சஷ்டி | Ṣaṣṭhyām tithau | षष्ठ्याम् तिथौ | షష్ఠ్యామ్ తిథౌ | ஷஷ்ட்யாம் திதௌ | Śukla 6 |
| tithi-07 | Saptamī | सप्तमी | సప్తమి | சப்தமி | Saptamyām tithau | सप्तम्याम् तिथौ | సప్తమ్యామ్ తిథౌ | ஸப்தம்யாம் திதௌ | Śukla 7 |
| tithi-08 | Aṣṭamī | अष्टमी | అష్టమి | அஷ்டமி | Aṣṭamyām tithau | अष्टम्याम् तिथौ | అష్టమ్యామ్ తిథౌ | அஷ்டம்யாம் திதௌ | Śukla 8 |
| tithi-09 | Navamī | नवमी | నవమి | நவமி | Navamyām tithau | नवम्याम् तिथौ | నవమ్యామ్ తిథౌ | நவம்யாம் திதௌ | Śukla 9 |
| tithi-10 | Daśamī | दशमी | దశమి | தசமி | Daśamyām tithau | दशम्याम् तिथौ | దశమ్యామ్ తిథౌ | தசம்யாம் திதௌ | Śukla 10 |
| tithi-11 | Ekādaśī | एकादशी | ఏకాదశి | ஏகாதசி | Ekādaśyām tithau | एकादश्याम् तिथौ | ఏకాదశ్యామ్ తిథౌ | ஏகாதச்யாம் திதௌ | Śukla 11 |
| tithi-12 | Dvādaśī | द्वादशी | ద్వాదశి | துவாதசி | Dvādaśyām tithau | द्वादश्याम् तिथौ | ద్వాదశ్యామ్ తిథౌ | த்வாதச்யாம் திதௌ | Śukla 12 |
| tithi-13 | Trayodaśī | त्रयोदशी | త్రయోదశి | திரயோதசி | Trayodaśyām tithau | त्रयोदश्याम् तिथौ | త్రయోదశ్యామ్ తిథౌ | த்ரயோதச்யாம் திதௌ | Śukla 13 |
| tithi-14 | Caturdaśī | चतुर्दशी | చతుర్దశి | சதுர்தசி | Caturdaśyām tithau | चतुर्दश्याम् तिथौ | చతుర్దశ్యామ్ తిథౌ | சதுர்தச்யாம் திதௌ | Śukla 14 |
| tithi-15 | Paurṇamāsī | पौर्णमासी | పౌర్ణమి | பௌர்ணமி | Paurṇamāsyām tithau | पौर्णमास्याम् तिथौ | పౌర్ణమాస్యామ్ తిథౌ | பௌர்ணமாஸ்யாம் திதௌ | Śukla 15; full moon; Pūrṇimā (पूर्णिमा), loc. Pūrṇimāyām also valid. |
| tithi-16 | Prathamā | प्रथमा | పాడ్యమి | பிரதமை | Prathamāyām tithau | प्रथमायाम् तिथौ | ప్రథమాయామ్ తిథౌ | ப்ரதமாயாம் திதௌ | Kṛṣṇa 1; Pratipad (प्रतिपद्), Pratipadā (प्रतिपदा) also used. See grammar notes. |
| tithi-17 | Dvitīyā | द्वितीया | విదియ | துவிதியை | Dvitīyāyām tithau | द्वितीयायाम् तिथौ | ద్వితీయాయామ్ తిథౌ | த்விதீயாயாம் திதௌ | Kṛṣṇa 2 |
| tithi-18 | Tṛtīyā | तृतीया | తదియ | திருதியை | Tṛtīyāyām tithau | तृतीयायाम् तिथौ | తృతీయాయామ్ తిథౌ | த்ருதீயாயாம் திதௌ | Kṛṣṇa 3 |
| tithi-19 | Caturthī | चतुर्थी | చవితి | சதுர்த்தி | Caturthyām tithau | चतुर्थ्याम् तिथौ | చతుర్థ్యామ్ తిథౌ | சதுர்த்யாம் திதௌ | Kṛṣṇa 4 |
| tithi-20 | Pañcamī | पञ्चमी | పంచమి | பஞ்சமி | Pañcamyām tithau | पञ्चम्याम् तिथौ | పంచమ్యామ్ తిథౌ | பஞ்சம்யாம் திதௌ | Kṛṣṇa 5 |
| tithi-21 | Ṣaṣṭhī | षष्ठी | షష్ఠి | சஷ்டி | Ṣaṣṭhyām tithau | षष्ठ्याम् तिथौ | షష్ఠ్యామ్ తిథౌ | ஷஷ்ட்யாம் திதௌ | Kṛṣṇa 6 |
| tithi-22 | Saptamī | सप्तमी | సప్తమి | சப்தமி | Saptamyām tithau | सप्तम्याम् तिथौ | సప్తమ్యామ్ తిథౌ | ஸப்தம்யாம் திதௌ | Kṛṣṇa 7 |
| tithi-23 | Aṣṭamī | अष्टमी | అష్టమి | அஷ்டமி | Aṣṭamyām tithau | अष्टम्याम् तिथौ | అష్టమ్యామ్ తిథౌ | அஷ்டம்யாம் திதௌ | Kṛṣṇa 8 |
| tithi-24 | Navamī | नवमी | నవమి | நவமி | Navamyām tithau | नवम्याम् तिथौ | నవమ్యామ్ తిథౌ | நவம்யாம் திதௌ | Kṛṣṇa 9 |
| tithi-25 | Daśamī | दशमी | దశమి | தசமி | Daśamyām tithau | दशम्याम् तिथौ | దశమ్యామ్ తిథౌ | தசம்யாம் திதௌ | Kṛṣṇa 10 |
| tithi-26 | Ekādaśī | एकादशी | ఏకాదశి | ஏகாதசி | Ekādaśyām tithau | एकादश्याम् तिथौ | ఏకాదశ్యామ్ తిథౌ | ஏகாதச்யாம் திதௌ | Kṛṣṇa 11 |
| tithi-27 | Dvādaśī | द्वादशी | ద్వాదశి | துவாதசி | Dvādaśyām tithau | द्वादश्याम् तिथौ | ద్వాదశ్యామ్ తిథౌ | த்வாதச்யாம் திதௌ | Kṛṣṇa 12 |
| tithi-28 | Trayodaśī | त्रयोदशी | త్రయోదశి | திரயோதசி | Trayodaśyām tithau | त्रयोदश्याम् तिथौ | త్రయోదశ్యామ్ తిథౌ | த்ரயோதச்யாம் திதௌ | Kṛṣṇa 13 |
| tithi-29 | Caturdaśī | चतुर्दशी | చతుర్దశి | சதுர்தசி | Caturdaśyām tithau | चतुर्दश्याम् तिथौ | చతుర్దశ్యామ్ తిథౌ | சதுர்தச்யாம் திதௌ | Kṛṣṇa 14 |
| tithi-30 | Amāvāsyā | अमावास्या | అమావాస్య | அமாவாசை | Amāvāsyāyām tithau | अमावास्यायाम् तिथौ | అమావాస్యాయామ్ తిథౌ | அமாவாஸ்யாயாம் திதௌ | Kṛṣṇa 15; new moon; Amāvāsyā, not Paurṇamāsī. |

## 7. Vāsara — weekdays

**वासर · వాసరం · வாஸரம்**

Sunday-first indexing follows the South Indian upākarman/ritual table. Everyday regional names are included; ritual synonyms are distinct from display labels. A traditional sunrise-based weekday may differ from a civil weekday before sunrise. Sources: [S1, S3, S4].

| ID | IAST name | Sanskrit name | Telugu name | Tamil name | Saṅkalpa IAST | Saṅkalpa Sanskrit | Saṅkalpa Telugu | Saṅkalpa Tamil | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| vasara-01 | Bhānu | भानु | ఆదివారం | ஞாயிற்றுக்கிழமை | Bhānu-vāsare | भानुवासरे | భాను వాసరే | பானு வாஸரே | Sunday; Ravi, Āditya, Sūrya also used. |
| vasara-02 | Indu | इन्दु | సోమవారం | திங்கட்கிழமை | Indu-vāsare | इन्दुवासरे | ఇందు వాసరే | இந்து வாஸரே | Monday; Soma, Candra also used. |
| vasara-03 | Bhauma | भौम | మంగళవారం | செவ்வாய்க்கிழமை | Bhauma-vāsare | भौमवासरे | భౌమ వాసరే | பௌம வாஸரே | Tuesday; Maṅgala, Aṅgāraka also used. |
| vasara-04 | Saumya | सौम्य | బుధవారం | புதன்கிழமை | Saumya-vāsare | सौम्यवासरे | సౌమ్య వాసరే | ஸௌம்ய வாஸரே | Wednesday; Budha also used. |
| vasara-05 | Guru | गुरु | గురువారం | வியாழக்கிழமை | Guru-vāsare | गुरुवासरे | గురు వాసరే | குரு வாஸரே | Thursday; Bṛhaspati also used. |
| vasara-06 | Bhṛgu | भृगु | శుక్రవారం | வெள்ளிக்கிழமை | Bhṛgu-vāsare | भृगुवासरे | భృగు వాసరే | ப்ருகு வாஸரே | Friday; Śukra also used. |
| vasara-07 | Sthira | स्थिर | శనివారం | சனிக்கிழமை | Sthira-vāsare | स्थिरवासरे | స్థిర వాసరే | ஸ்திர வாஸரே | Saturday; Manda, Śani also used. |

## 8. Nakṣatra — lunar mansions

**नक्षत्र · నక్షత్రం · நக்ஷத்ரம்**

The standard 27-part zodiac order begins at Aśvinī. Abhijit is attested in traditional lists but is excluded from the ordinary 27 equal-segment index. Tamil and Telugu calendar names may be different Sanskrit-derived names or regional equivalents. Sources: [S1, S4, S5, S6, S7].

| ID | IAST name | Sanskrit name | Telugu name | Tamil name | Saṅkalpa IAST | Saṅkalpa Sanskrit | Saṅkalpa Telugu | Saṅkalpa Tamil | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| nakshatra-01 | Aśvinī | अश्विनी | అశ్విని | அஸ்வினி | Aśvinī-nakṣatre | अश्विनी नक्षत्रे | అశ్వినీ నక్షత్రే | அஸ்வினீ நக்ஷத்ரே | — |
| nakshatra-02 | Bharaṇī | भरणी | భరణి | பரணி | Bharaṇī-nakṣatre | भरणी नक्षत्रे | భరణీ నక్షత్రే | பரணீ நக்ஷத்ரே | Apabharaṇī (अपभरणी) in some Vedic/ritual lists. |
| nakshatra-03 | Kṛttikā | कृत्तिका | కృత్తిక | கார்த்திகை | Kṛttikā-nakṣatre | कृत्तिका नक्षत्रे | కృత్తికా నక్షత్రే | க்ருத்திகா நக்ஷத்ரே | — |
| nakshatra-04 | Rohiṇī | रोहिणी | రోహిణి | ரோகிணி | Rohiṇī-nakṣatre | रोहिणी नक्षत्रे | రోహిణీ నక్షత్రే | ரோஹிணீ நக்ஷத்ரே | — |
| nakshatra-05 | Mṛgaśīrṣa | मृगशीर्ष | మృగశిర | மிருகசீரிடம் | Mṛgaśīrṣa-nakṣatre | मृगशीर्ष नक्षत्रे | మృగశీర్ష నక్షత్రే | ம்ருகசீர்ஷ நக்ஷத்ரே | Mṛgaśiras / Mṛgaśīrṣa / Mṛgaśirā; Telugu Mṛgaśira. |
| nakshatra-06 | Ārdrā | आर्द्रा | ఆరుద్ర | திருவாதிரை | Ārdrā-nakṣatre | आर्द्रा नक्षत्रे | ఆర్ద్రా నక్షత్రే | ஆர்த்ரா நக்ஷத்ரே | — |
| nakshatra-07 | Punarvasu | पुनर्वसु | పునర్వసు | புனர்பூசம் | Punarvasu-nakṣatre | पुनर्वसु नक्षत्रे | పునర్వసు నక్షత్రే | புனர்வஸு நக்ஷத்ரே | Vedic dual Punarvasū also occurs. |
| nakshatra-08 | Puṣya | पुष्य | పుష్యమి | பூசம் | Puṣya-nakṣatre | पुष्य नक्षत्रे | పుష్య నక్షత్రే | புஷ்ய நக்ஷத்ரே | Tiṣya (तिष्य) is a traditional alternative. |
| nakshatra-09 | Āśleṣā | आश्लेषा | ఆశ్లేష | ஆயில்யம் | Āśleṣā-nakṣatre | आश्लेषा नक्षत्रे | ఆశ్లేషా నక్షత్రే | ஆஸ்லேஷா நக்ஷத்ரே | — |
| nakshatra-10 | Maghā | मघा | మఖ | மகம் | Maghā-nakṣatre | मघा नक्षत्रे | మఘా నక్షత్రే | மகா நக்ஷத்ரே | — |
| nakshatra-11 | Pūrvaphalgunī | पूर्वफल्गुनी | పుబ్బ | பூரம் | Pūrvaphalgunī-nakṣatre | पूर्वफल्गुनी नक्षत्रे | పూర్వఫల్గునీ నక్షత్రే | பூர்வ பல்குனீ நக்ஷத்ரே | Telugu Pubba; Tamil Pūram. Also Pūrvā Phalgunī in non-compounded naming. |
| nakshatra-12 | Uttaraphalgunī | उत्तरफल्गुनी | ఉత్తర | உத்திரம் | Uttaraphalgunī-nakṣatre | उत्तरफल्गुनी नक्षत्रे | ఉత్తరఫల్గునీ నక్షత్రే | உத்தர பல்குனீ நக்ஷத்ரே | Telugu Uttara; Tamil Uttiram. Also Uttarā Phalgunī. |
| nakshatra-13 | Hasta | हस्त | హస్త | ஹஸ்தம் | Hasta-nakṣatre | हस्त नक्षत्रे | హస్త నక్షత్రే | ஹஸ்த நக்ஷத்ரே | Tamil அஸ்தம் / அத்தம் also used. |
| nakshatra-14 | Citrā | चित्रा | చిత్త | சித்திரை | Citrā-nakṣatre | चित्रा नक्षत्रे | చిత్రా నక్షత్రే | சித்ரா நக்ஷத்ரே | — |
| nakshatra-15 | Svāti | स्वाति | స్వాతి | சுவாதி | Svāti-nakṣatre | स्वाति नक्षत्रे | స్వాతి నక్షత్రే | ஸ்வாதி நக்ஷத்ரே | — |
| nakshatra-16 | Viśākhā | विशाखा | విశాఖ | விசாகம் | Viśākhā-nakṣatre | विशाखा नक्षत्रे | విశాఖా నక్షత్రే | விசாகா நக்ஷத்ரே | — |
| nakshatra-17 | Anurādhā | अनुराधा | అనూరాధ | அனுஷம் | Anurādhā-nakṣatre | अनुराधा नक्षत्रे | అనురాధా నక్షత్రే | அனுராதா நக்ஷத்ரே | Telugu Anūrādha conventional; Sanskrit Anurādhā. |
| nakshatra-18 | Jyeṣṭhā | ज्येष्ठा | జ్యేష్ఠ | கேட்டை | Jyeṣṭhā-nakṣatre | ज्येष्ठा नक्षत्रे | జ్యేష్ఠా నక్షత్రే | ஜ்யேஷ்டா நக்ஷத்ரே | — |
| nakshatra-19 | Mūla | मूल | మూల | மூலம் | Mūla-nakṣatre | मूल नक्षत्रे | మూల నక్షత్రే | மூல நக்ஷத்ரே | — |
| nakshatra-20 | Pūrvāṣāḍhā | पूर्वाषाढा | పూర్వాషాఢ | பூராடம் | Pūrvāṣāḍhā-nakṣatre | पूर्वाषाढा नक्षत्रे | పూర్వాషాఢా నక్షత్రే | பூர்வாஷாடா நக்ஷத்ரே | — |
| nakshatra-21 | Uttarāṣāḍhā | उत्तराषाढा | ఉత్తరాషాఢ | உத்திராடம் | Uttarāṣāḍhā-nakṣatre | उत्तराषाढा नक्षत्रे | ఉత్తరాషాఢా నక్షత్రే | உத்தராஷாடா நக்ஷத்ரே | — |
| nakshatra-22 | Śravaṇa | श्रवण | శ్రవణం | திருவோணம் | Śravaṇa-nakṣatre | श्रवण नक्षत्रे | శ్రవణ నక్షత్రే | ச்ரவண நக்ஷத்ரே | — |
| nakshatra-23 | Dhaniṣṭhā | धनिष्ठा | ధనిష్ఠ | அவிட்டம் | Dhaniṣṭhā-nakṣatre | धनिष्ठा नक्षत्रे | ధనిష్ఠా నక్షత్రే | தனிஷ்டா நக்ஷத்ரே | Śraviṣṭhā (श्रविष्ठा) is a traditional alternative. |
| nakshatra-24 | Śatabhiṣak | शतभिषक् | శతభిషం | சதயம் | Śatabhiṣak-nakṣatre | शतभिषक् नक्षत्रे | శతభిషక్ నక్షత్రే | சதபிஷக் நக்ஷத்ரே | Śatabhiṣaj (stem), Śatabhiṣā, Śatatārā; preserve the ordinal. The displayed compound is segmented. |
| nakshatra-25 | Pūrvabhādrapadā | पूर्वभाद्रपदा | పూర్వాభాద్ర | பூரட்டாதி | Pūrvabhādrapadā-nakṣatre | पूर्वभाद्रपदा नक्षत्रे | పూర్వభాద్రపదా నక్షత్రే | பூர்வ பாத்ரபதா நக்ஷத்ரே | Pūrvaproṣṭhapadā (पूर्वप्रोष्ठपदा); also Pūrvā Bhādrapadā. |
| nakshatra-26 | Uttarabhādrapadā | उत्तरभाद्रपदा | ఉత్తరాభాద్ర | உத்திரட்டாதி | Uttarabhādrapadā-nakṣatre | उत्तरभाद्रपदा नक्षत्रे | ఉత్తరభాద్రపదా నక్షత్రే | உத்தர பாத்ரபதா நக்ஷத்ரே | Uttaraproṣṭhapadā (उत्तरप्रोष्ठपदा); also Uttarā Bhādrapadā. |
| nakshatra-27 | Revatī | रेवती | రేవతి | ரேவதி | Revatī-nakṣatre | रेवती नक्षत्रे | రేవతీ నక్షత్రే | ரேவதீ நக்ஷத்ரே | — |

## 9. Nitya yoga — 27 yogas

**नित्ययोग · నిత్యయోగం · நித்ய யோகம்**

The nitya-yoga index divides the normalized sum of solar and lunar sidereal longitudes into 27 parts (13°20′ each). Do not substitute special weekday-nakṣatra combinations such as Amṛta or Siddha in place of this list. Siddha at index 21 is the nitya-yoga name; it is not automatically the other type of Siddha yoga. Sources: [S4, S5, S6, S10].

| ID | IAST name | Sanskrit name | Telugu name | Tamil name | Saṅkalpa IAST | Saṅkalpa Sanskrit | Saṅkalpa Telugu | Saṅkalpa Tamil | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| yoga-01 | Viṣkambha | विष्कम्भ | విష్కంభ | விஷ்கம்பம் | Viṣkambha-yoge | विष्कम्भयोगे | విష్కంభ యోగే | விஷ்கம்ப யோகே | Viśvakumbha (विश्वकुम्भ) is a variant in [S4]; Telugu/Tamil spelling varies. |
| yoga-02 | Prīti | प्रीति | ప్రీతి | ப்ரீதி | Prīti-yoge | प्रीतियोगे | ప్రీతి యోగే | ப்ரீதி யோகே | — |
| yoga-03 | Āyuṣmān | आयुष्मान् | ఆయుష్మాన్ | ஆயுஷ்மான் | Āyuṣmad-yoge | आयुष्मद्योगे | ఆయుష్మద్ యోగే | ஆயுஷ்மத் யோகே | Nominative Āyuṣmān; compound stem Āyuṣmat → Āyuṣmad before y. |
| yoga-04 | Saubhāgya | सौभाग्य | సౌభాగ్య | சௌபாக்கியம் | Saubhāgya-yoge | सौभाग्ययोगे | సౌభాగ్య యోగే | ஸௌபாக்ய யோகே | — |
| yoga-05 | Śobhana | शोभन | శోభన | சோபனம் | Śobhana-yoge | शोभनयोगे | శోభన యోగే | சோபன யோகே | — |
| yoga-06 | Atigaṇḍa | अतिगण्ड | అతిగండ | அதிகண்டம் | Atigaṇḍa-yoge | अतिगण्डयोगे | అతిగండ యోగే | அதிகண்ட யோகே | Atikaṇṭha (अतिकण्ठ) is attested in [S4]; standard Atigaṇḍa. |
| yoga-07 | Sukarmā | सुकर्मा | సుకర్మ | சுகர்மம் | Sukarma-yoge | सुकर्मयोगे | సుకర్మ యోగే | ஸுகர்ம யோகே | Common label Sukarmā (nominative); compound Sukarma. |
| yoga-08 | Dhṛti | धृति | ధృతి | திருதி | Dhṛti-yoge | धृतियोगे | ధృతి యోగే | திருதி யோகே | — |
| yoga-09 | Śūla | शूल | శూల | சூலம் | Śūla-yoge | शूलयोगे | శూల యోగే | சூல யோகே | — |
| yoga-10 | Gaṇḍa | गण्ड | గండ | கண்டம் | Gaṇḍa-yoge | गण्डयोगे | గండ యోగే | கண்ட யோகே | — |
| yoga-11 | Vṛddhi | वृद्धि | వృద్ధి | விருத்தி | Vṛddhi-yoge | वृद्धियोगे | వృద్ధి యోగే | வ்ருத்தி யோகே | — |
| yoga-12 | Dhruva | ध्रुव | ధ్రువ | துருவம் | Dhruva-yoge | ध्रुवयोगे | ధ్రువ యోగే | த்ருவ யோகே | — |
| yoga-13 | Vyāghāta | व्याघात | వ్యాఘాత | வியாகாதம் | Vyāghāta-yoge | व्याघातयोगे | వ్యాఘాత యోగే | வ்யாகாத யோகே | — |
| yoga-14 | Harṣaṇa | हर्षण | హర్షణ | ஹர்ஷணம் | Harṣaṇa-yoge | हर्षणयोगे | హర్షణ యోగే | ஹர்ஷண யோகே | Tamil அரிசணம் also attested. |
| yoga-15 | Vajra | वज्र | వజ్ర | வஜ்ரம் | Vajra-yoge | वज्रयोगे | వజ్ర యోగే | வஜ்ர யோகே | Tamil வச்சிரம் also attested. |
| yoga-16 | Siddhi | सिद्धि | సిద్ధి | சித்தி | Siddhi-yoge | सिद्धियोगे | సిద్ధి యోగే | சித்தி யோகே | — |
| yoga-17 | Vyatīpāta | व्यतीपात | వ్యతీపాత | வியதீபாதம் | Vyatīpāta-yoge | व्यतीपातयोगे | వ్యతీపాత యోగే | வ்யதீபாத யோகே | Tamil வியாதிபாதம் also attested. |
| yoga-18 | Varīyān | वरीयान् | వరీయాన్ | வரியான் | Varīyo-yoge | वरीयोयोगे | వరీయో యోగే | வரீயோ யோகே | Nominative Varīyān; comparative stem Varīyas; compound Varīyo-yoga. Regional Variyān/Vārīyān also seen. |
| yoga-19 | Parigha | परिघ | పరిఘ | பரிகம் | Parigha-yoge | परिघयोगे | పరిఘ యోగే | பரிக யோகே | — |
| yoga-20 | Śiva | शिव | శివ | சிவம் | Śiva-yoge | शिवयोगे | శివ యోగే | சிவ யோகே | — |
| yoga-21 | Siddha | सिद्ध | సిద్ధ | சித்தம் | Siddha-yoge | सिद्धयोगे | సిద్ధ యోగే | சித்த யோகே | — |
| yoga-22 | Sādhya | साध्य | సాధ్య | சாத்தியம் | Sādhya-yoge | साध्ययोगे | సాధ్య యోగే | ஸாத்ய யோகே | — |
| yoga-23 | Śubha | शुभ | శుభ | சுபம் | Śubha-yoge | शुभयोगे | శుభ యోగే | சுப யோகே | — |
| yoga-24 | Śukla | शुक्ल | శుక్ల | சுப்பிரம் | Śukla-yoge | शुक्लयोगे | శుక్ల యోగే | சுப்ர யோகே | Tamil Śubhra (शुभ्र; சுப்பிரம்), rather than Śukla; same ordinal [S4, S6]. Tamil recitation below uses Śubhra. |
| yoga-25 | Brahma | ब्रह्म | బ్రహ్మ | பிராமியம் | Brahma-yoge | ब्रह्मयोगे | బ్రహ్మ యోగే | ப்ராம்ய யோகே | Tamil Brāmya/Brāhmya (பிராமியம்); [S4] prints भ्राम्य (Bhrāmya). Exact Sanskrit spelling of this variant needs local verification. Tamil recitation uses regional label; generic Sanskrit Brahma. |
| yoga-26 | Indra | इन्द्र | ఐంద్ర | ஐந்திரம் | Indra-yoge | इन्द्रयोगे | ఐంద్ర యోగే | ஐந்த்ர யோகே | Aindra (ऐन्द्र), Māhendra (माहेन्द्र) also occur; Telugu/Tamil recitation uses Aindra. |
| yoga-27 | Vaidhṛti | वैधृति | వైధృతి | வைதிருதி | Vaidhṛti-yoge | वैधृतियोगे | వైధృతి యోగే | வைதிருதி யோகே | — |

## 10. Karaṇa — eleven names

**करण · కరణం · கரணம்**

Seven movable names followed by four fixed names. This classification order is not the order of the 60 half-tithi occurrences. Sources: [S4, S5, S6].

| ID | IAST name | Sanskrit name | Telugu name | Tamil name | Saṅkalpa IAST | Saṅkalpa Sanskrit | Saṅkalpa Telugu | Saṅkalpa Tamil | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| karana-01 | Bava | बव | బవ | பவம் | Bava-karaṇe | बव करणे | బవ కరణే | பவ கரணே | Movable; Bava is the standard spelling, not a requirement to replace ritual Bhava in every tradition. |
| karana-02 | Bālava | बालव | బాలవ | பாலவம் | Bālava-karaṇe | बालव करणे | బాలవ కరణే | பாலவ கரணே | Movable. |
| karana-03 | Kaulava | कौलव | కౌలవ | கௌலவம் | Kaulava-karaṇe | कौलव करणे | కౌలవ కరణే | கௌலவ கரணே | Movable. |
| karana-04 | Taitila | तैतिल | తైతిల | சைதுளை | Taitila-karaṇe | तैतिल करणे | తైతిల కరణే | தைதில கரணே | Movable; Taitula (तैतुल) and Tamil சைதுளை also occur. |
| karana-05 | Gara | गर | గర | கரசை | Gara-karaṇe | गर करणे | గర కరణే | கர கரணே | Movable; Garaja (गरज); Tamil கரசை. |
| karana-06 | Vaṇija | वणिज | వణిజ | வனசை | Vaṇija-karaṇe | वणिज करणे | వణిజ కరణే | வணிஜ கரணே | Movable; Vaṇij (वणिज्) / Vaṇik alternate stem; Vaṇija calendar label selected. |
| karana-07 | Viṣṭi | विष्टि | విష్టి | பத்திரை | Viṣṭi-karaṇe | विष्टि करणे | విష్టి కరణే | விஷ்டி கரணே | Movable; alias Bhadrā (भद्रा); Tamil பத்திரை. |
| karana-08 | Śakuni | शकुनि | శకుని | சகுனி | Śakuni-karaṇe | शकुनि करणे | శకుని కరణే | சகுனி கரணே | Fixed; half-tithi 58, second half of Kṛṣṇa Caturdaśī. |
| karana-09 | Catuṣpāda | चतुष्पाद | చతుష్పాద | சதுஷ்பாதம் | Catuṣpāda-karaṇe | चतुष्पाद करणे | చతుష్పాద కరణే | சதுஷ்பாத கரணே | Fixed; half-tithi 59, first half of Amāvāsyā. |
| karana-10 | Nāgava | नागव | నాగవ | நாகவம் | Nāgava-karaṇe | नागव करणे | నాగవ కరణే | நாகவ கரணே | Fixed; half-tithi 60, second half of Amāvāsyā. Nāga (नाग) also used. |
| karana-11 | Kiṃstughna | किंस्तुघ्न | కింస్తుఘ్న | கிமிஸ்துக்கினம் | Kiṃstughna-karaṇe | किंस्तुघ्न करणे | కింస్తుఘ్న కరణే | கிம்ஸ்துக்ன கரணே | Fixed; half-tithi 1, first half of Śukla Prathamā. |

### Karaṇa occurrence map (amānta elongation index)

Number half-tithis 1 to 60, starting with the first half of Śukla Prathamā:

- 1: Kiṃstughna.
- 2–57: repeat the ordered 7-name list Bava → Bālava → Kaulava → Taitila → Gara → Vaṇija → Viṣṭi, eight times.
- 58: Śakuni; 59: Catuṣpāda; 60: Nāgava.

For a zero-based half-tithi index h (0–59), h=0 selects karana-11; 1–56 select karana-(1 + (h−1) mod 7); 57, 58, 59 select karana-08, 09, 10. The mapping is independent of how a calendar groups dates into lunar months.

## 11. Saṅkalpa grammar and ritual profiles

### 11.1 Individual name vs phrase

| Category | Construction | Explanation |
|---|---|---|
| Saṃvatsara | name + nāma saṃvatsare | The year label is named; locative singular of masculine saṃvatsara is saṃvatsare. Treat the lexical label as a quoted name. |
| Ayana | Uttarāyaṇe / Dakṣiṇāyane | Locative singular of the neuter names; dental vs retroflex n matters. |
| Ṛtu | name + ṛtau | Locative singular of masculine u-stem ṛtu; not ṛte. In compounds apply a/ā + ṛ → ar where relevant. |
| Solar māsa | name + māse | Locative singular of māsa; Dhanus → Dhanur-māse. |
| Pakṣa | name + pakṣe | Locative singular of masculine pakṣa. |
| Tithi | inflected feminine tithi + tithau | Tithi name agrees in locative: Prathamāyām, Dvitīyāyām, Caturthyām, Paurṇamāsyām, Amāvāsyāyām. |
| Vāsara | name + vāsare | Locative of masculine vāsara. Alternative ritual formula uses vāsara-yuktāyām. |
| Nakṣatra | name + nakṣatre | Locative of neuter nakṣatra in named compound; alternative nakṣatra-yuktāyām. |
| Nitya yoga | compound stem + yoge | Locative of masculine yoga. āyuṣmat and varīyas have specific compound forms; do not derive them using nominative labels. |
| Karaṇa | name + karaṇe | Locative of neuter karaṇa; use the calendar name as compound member or spoken label. |

A traditional first tithi can be called **Pratipad** (प्रतिपद्, locative प्रतिपदि, pratipadi), **Pratipadā** (प्रतिपदा, locative प्रतिपदायाम्, pratipadāyām), or **Prathamā** (प्रथमा, locative प्रथमायाम्, prathamāyām). The latter is selected for the South Indian ritual profile, attested in [S1]. Do not generate *pratipadyām* from these forms.

For the full moon, **Paurṇamāsī** (पौर्णमासी) → **Paurṇamāsyām** is directly attested in [S1]. **Pūrṇimā** is a valid alternative; its locative is **Pūrṇimāyām**. **Amāvāsyā** → **Amāvāsyāyām** is the distinct new-moon name. The locative of tithi itself is **tithau** (तिथौ).

Word-boundary notation: before a following consonant, word-final m in connected Sanskrit may be written as anusvāra (e.g., प्रथमायां तिथौ). Tables keep the unsandhied locative ending -yām/-āyām with final म् so a parser can store the morpheme unambiguously. Some liturgical conventions simply use a name followed by tithau; the inflected form is preferred here.

### 11.2 A named-yoga, named-karaṇa profile

A synthetic (not date-computed) example demonstrates all ten fields:

- **IAST:** Parābhava nāma saṃvatsare, Uttarāyaṇe, Vasanta ṛtau, Meṣa-māse, Śukla-pakṣe, Pañcamyām tithau, Bhānu-vāsare, Rohiṇī-nakṣatre, Prīti-yoge, Bava-karaṇe.
- **Sanskrit:** पराभव नाम संवत्सरे, उत्तरायणे, वसन्त ऋतौ, मेषमासे, शुक्लपक्षे, पञ्चम्याम् तिथौ, भानुवासरे, रोहिणी नक्षत्रे, प्रीतियोगे, बव करणे।
- **Telugu:** పరాభవ నామ సంవత్సరే, ఉత్తరాయణే, వసంత ఋతౌ, మేష మాసే, శుక్ల పక్షే, పంచమ్యామ్ తిథౌ, భాను వాసరే, రోహిణీ నక్షత్రే, ప్రీతి యోగే, బవ కరణే।
- **Tamil:** பராபவ நாம ஸம்வத்ஸரே, உத்தராயணே, வஸந்த ருதௌ, மேஷ மாஸே, சுக்ல பக்ஷே, பஞ்சம்யாம் திதௌ, பானு வாஸரே, ரோஹிணீ நக்ஷத்ரே, ப்ரீதி யோகே, பவ கரணே.

This is a demonstration of phrase composition, not a claim about a historical date, and not a full mantra. The generic named-yoga/karaṇa construction is a grammar-based rendering.

### 11.3 Alternative traditional recitation

Published South Indian prayoga practices [S1, S3] also employ:

- vāsara-yuktāyām (वासरयुक्तायाम्) and nakṣatra-yuktāyām (नक्षत्रयुक्तायाम्), with the two day/star names before those compounds. The feminine locative agrees with the implied tithi.
- śubha-yoga, śubha-karaṇa (शुभयोग, शुभकरण), rather than necessarily saying the name of each actual yoga or karaṇa. Another tradition uses Viṣṇu-yoga, Viṣṇu-karaṇa. Do not interpret these liturgical descriptors as calendar indices.
- puṇya-tithau or śubha-tithau instead of bare tithau.
- A solar month profile for Tamil practice and a lunar-month profile for Telugu practice. A single Sanskrit recitation convention must not make the selected calendar wrong.

A Vadhiyar Calendar app should make the calendar profile (solar/lunar) and ritual template independent selections. Provide a local priest/family preference for variants, not a global search-and-replace. For a Tamil profile, some options in the notes that matter in practice are year 15 Viṣu, year 47 Pramādīśa, yoga 24 Śubhra, yoga 25 regional Brāmya/Brāhmya and yoga 26 Aindra/Māhendra, and alternative weekday names. The selected recitation entries are representative, not an assertion that one family uses all variants together.

## 12. Mapping and localization contract

Use ID, not the displayed strings, as the primary key. The one-based ordinal is the suffix of each ID; convert to zero-based only at the calculation boundary. A suggested application record:

```json
{
  "id": "tithi-15",
  "category": "tithi",
  "ordinal": 15,
  "paksha": "paksha-01",
  "paksha_ordinal": 15,
  "names": {
    "en_IAST": "Paurṇamāsī",
    "sa_Deva": "पौर्णमासी",
    "te_Telu": "పౌర్ణమి",
    "ta_Taml": "பௌர்ணமி"
  },
  "sankalpa": {
    "en_IAST": "Paurṇamāsyām tithau",
    "sa_Deva": "पौर्णमास्याम् तिथौ",
    "te_Telu": "పౌర్ణమాస్యామ్ తిథౌ",
    "ta_Taml": "பௌர்ணமாஸ்யாம் திதௌ"
  },
  "aliases": ["Pūrṇimā"],
  "source_ids": ["S1", "S4", "S5", "S6"]
}
```

Implementation safeguards:

- Keep all strings NFC-normalized. Preserve diacritics and script lengths; do not encode IAST by replacing it with ASCII as the primary label.
- Avoid reverse mapping from a display name to ordinal; e.g. சித்திரை can be a month or a nakṣatra, and tithi names repeat in two pakṣas.
- The solar sign index 1–12 and tithi/yoga/nakṣatra ordinals are separate domains.
- The local calendar authorities decide time boundaries and year transition. For the present South Indian 60-year cycle, 2026–27 is Parābhava (year-40); the Tamil and Telugu calendar new-year boundaries differ.
- Karaṇa fixed/movable classification and occurrence map must be stored separately from the list order.
- An alias must preserve category, ordinal, script and profile; do not create a new ordinal for an alias.
- Separate ritual day-selection rules (śrāddha, tarpaṇa, vrata, daily ritual) from label localization.

## 13. Source register and traceability

The following resources were inspected on 2026-12-20. Names and indices are factual calendrical terminology. The tables are independently assembled and reconciled; they are not a reproduction of a single source.

| Source | Reference | Checked scope and limitations |
|---|---|---|
| S1 | Sunder Kidāmbi, [Yajur-upākarmaprayogaḥ](https://prapatti.com/ebooks/sanskrit/upaakarma.pdf), printed pp. 2–3 and 29–34, tables 2–8 | South Indian Sanskrit ritual tables (years, ayana, ṛtu, solar and lunar months, weekdays, nakṣatras), use of Prathamā/Paurṇamāsī locatives and yuktāyām formula. Some names differ from other lists. |
| S2 | [Saṃvādasamgrahaḥ, chapter 10](https://bharatiya-jnana-sarita.info/pdfs/FinalSamvadsangrahah_Chapter_10.pdf), table 2 and section 3 | Independent 60-year sequence, solar months, pakṣa. Some historical names differ by ordinal; not a single authority on modern Tamil ritual wording. |
| S3 | Dinamalar Temple, [ஸங்கல்பம்](https://temple.dinamalar.com/news_detail.php?id=85778) | Tamil ritual names, solar month/season and weekday mapping and variants. Page has numbering/typographical omissions in the year list; corroborated rather than copied blindly. |
| S4 | [Bālabodha Saṅgraham – 2](https://sanskritdocuments.org/sites/prkannan/Balabodha%20Sangraham%20-%202.pdf), lessons 2–3, printed pp. 9–16 | Sanskrit calendrical terms, tithi sequence, weekday aliases, nakṣatra and yoga sequence and karaṇa classes; records alternative South Indian yoga spellings. Its order of fixed karaṇa names and transliterations are not used uncritically. |
| S5 | Drik Pañcāṅga, [Telugu-script monthly Pañcāṅga](https://www.drikpanchang.com/telugu/panchanga/telugu-month-panchanga.html?lang=te) | Telugu native label lists for tithis, nakṣatras, yogas, karaṇas, years, zodiac. Presentational spellings vary. Dynamic page; reference is the lists, not day-specific calculations. |
| S6 | Drik Pañcāṅga, [Tamil-script monthly Pañcāṅga](https://www.drikpanchang.com/tamil/tamil-month-panchangam.html?lang=ta), and [Devanagari view](https://www.drikpanchang.com/tamil/tamil-month-panchangam.html?lang=hi) | Tamil calendar labels, variants of yoga/karana, all twelve solar months, lists in Tamil and Devanagari. The Hindi localization is corroborative script evidence, not an independent Sanskrit grammar authority. |
| S7 | Sringeri Sharada Peetham, [Viśvāvasu Telugu Pañcāṅga 2025–26](https://www.sringeri.net/assets/documents/panchangam/Telugu-1-Viswavasu_Telugu_Panchangam_2025-26_Sringeri.pdf), p. 27; TTD, [Viśvāvasu Siddhānta Pañcāṅga 1965–66](https://ebooks.tirumala.org/downloads/sri_viswasu_nama_samvatsara_sidhanta_panchamgam_1965-66.pdf#page=22) | Institutional Telugu attestations for zodiac and nakṣatra labels, including regional abbreviations. |
| S8 | Telugu Association of Greater Chicago, [Telugu Samvatsaralu](https://www.tagc.org/telugu-samvatsaralu.html), and [Tamil year list](https://www.tamilsurangam.in/astrology/astrology_articles/tamil_years.html) | Regional year labels and ordinal cross-check. Tamil spellings not uniform across sources; selected established forms. |
| S9 | Drik Pañcāṅga, [Dīpāvalī Saṅkalpa](https://www.drikpanchang.com/puja-vidhi/sankalpa/deepavali/deepavali-lakshmi-puja-sankalpa.html) | Example of name-compound tithi and pakṣa formula, demonstrating a different regional ritual style. |
| S10 | Veda Samskruti Samiti, K. T. Bhavani, [Panchangam](https://vedasamskrutisamiti.org.in/wp-content/uploads/2024/05/24-Oct-22-Panchangam-By-KT-Bhavani.pdf); [Tamil yoga–karaṇa guide](https://tamilcal.com/ta/guide/yoga-karana) | Secondary comparison of standard yoga sequence and Tamil spellings. The Tamil guide corroborates the fixed positions; the occurrence map follows the classical half-tithi definition and [S4]. |
| S11 | M. R. Kale, [A Higher Sanskrit Grammar](https://hinduismsanatan.com/wp-content/uploads/2018/03/higher-sanskrit-grammer.pdf), ch. II, §§ 18–19 | Grammar reference for compound sandhi and word-boundary presentation. Used for the distinction between segmented labels and fully joined words; not a calendar-specific ritual attestation. |

## 14. Quality review and release status

| Criterion | Result | Evidence / limitation |
|---|---|---|
| AC-01 | PASS | 184 rows, with 60/2/6/12/2/30/7/27/27/11 category counts. |
| AC-02 | PASS | Four nonempty name fields and four nonempty ritual fields in each row. |
| AC-03 | REVIEWED, with qualifications | Grammar reviewed against [S1, S3, S4] and ordinary Sanskrit compound and locative rules. Fully named yoga/karaṇa expressions are constructed; not every individual regional-script recitation is attested verbatim in a liturgical manual. |
| AC-04 | PASS | Canonical ordinal sequence cross-checked; karaṇa occurrence map covers 60 half-tithis. |
| AC-05 | REVIEWED, with qualifications | All 368 IAST–Devanagari pairs (name and ritual phrase) mechanically cross-transliterated and matched; regional calendar labels compared against source lists. Tamil and Telugu phonetic readings retain regional forms and are editorial where not independently printed. |
| AC-06 | PARTIAL | Source register present; variant conflicts preserved. Exact Sanskrit form for Tamil yoga 25 and some historical year-name variants needs local textual or priest verification. |
| AC-07 | PASS | UTF-8/NFC and uniform table structure checked programmatically. Unique stable IDs. |
| AC-08 | PASS for structure; conditional for ritual publication | A second structural validation and linguistic review performed: 184 unique IDs, 10 data tables, 1,472 populated name/ritual fields, 368 matching IAST/Devanagari pairs, correct script ranges and 60 karaṇa positions. Production Saṅkalpa recitation still requires confirmation against the intended family's prayoga and priest, especially the Tamil variant profile. |

**Remaining uncertainties (UNVERIFIED / profile dependent):**

1. No single source mandates all regional spellings. In particular year 4, 5, 6, 8, 10, 13, 15, 17, 31, 46–47, 50, 52, 54, 57–58 and 60 have alternate forms. Confirm the Vākya Pañcāṅga publisher used by the application.
2. Yoga 24–26 have substantially different Tamil and generic Sanskrit labels; preserve the mapping by ordinal, and confirm the exact Tamil ritual Sanskrit recitation (particularly the printed alternatives ब्राम्य/भ्राम्य/ब्राह्म्य).
3. The regional-script recitation columns are editorial pronunciation aids, not a claim of 184 separately sourced Telugu/Tamil mantras. A qualified Sanskrit/Tamil/Telugu reviewer should confirm them before using this data as a canonical chanting source.
4. Rules for the family tradition's Vedic branch, geographical Saṅkalpa, adhika/kṣaya lunar months, pre-sunrise and ritual-specific date selection are not defined here.

**Release recommendation:** suitable as a versioned terminology and localization reference for development. Treat the ritual profile as reviewed but not priest-certified. Store any local corrections as profile overrides while retaining each stable ID.
