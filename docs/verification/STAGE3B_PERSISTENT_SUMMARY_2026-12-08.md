# Recorded Stage 3B speech-to-Hindi results

Real pretrained outputs from licensed Google FLEURS Kannada audio. All translations remain unreviewed; explicit confirmation actions in these runs were programmatic technical tests, not native/clinical judgments. Human review time is excluded.

| Clip | Mode | Audio s | Preprocess s | ASR load s | ASR inference s | MT load s | MT inference s | Processing wall s |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fleurs-kn-dev-1512 | baseline | 23.58 | 0.695 | 38.474 | 2.890 | 12.750 | 9.699 | 64.531 |
| fleurs-kn-dev-1601 | baseline | 12.78 | 0.249 | 0.000 | 1.315 | 0.000 | 5.048 | 6.617 |
| fleurs-kn-dev-1519 | baseline | 11.70 | 0.227 | 0.000 | 1.196 | 0.000 | 5.687 | 7.118 |
| fleurs-kn-dev-1512 | glossary | 23.58 | 0.427 | 0.000 | 4.586 | 0.000 | 9.690 | 14.720 |
| fleurs-kn-dev-1601 | glossary | 12.78 | 0.266 | 0.000 | 1.411 | 0.000 | 5.672 | 7.358 |
| fleurs-kn-dev-1519 | glossary | 11.70 | 0.226 | 0.000 | 1.291 | 0.000 | 7.021 | 8.546 |

6 technical turns, 3 distinct clips. ASR micro WER 12.00%; CER 1.59%. Repeated modes are not additional independent clips.

Peak sampled combined process RSS: 3016.55 MiB.
Minimum sampled WSL available RAM: 4987.50 MiB of 7607.87 MiB.

100 ms simultaneous /proc statm RSS sum of worker + evaluator (shared pages counted twice); /proc MemTotal-MemAvailable separately

Clinical-term, numeric and negation accuracy: pending suitable consented recordings and independent annotations.

## fleurs-kn-dev-1512 — baseline

Actual ASR transcript:

```text
 ಈ ಹೊಸ ವಾತಾವರಣವು ವಿಭಿನ್ನ ಸಂಪನ್ಮೂಲಗಳು ಮತ್ತು ವಿಭಿನ್ನ ಪ್ರತಿಸ್ಪರ್ಧಿಗಳನ್ನು ಹೊಂದಿದೆ ಹೀಗಾಗಿ ಈ ಹಿಂದೆ ಅಗತ್ಯವಿದ್ದುದಕ್ಕಿಂತ ಸುಸ್ಥಿರ ಪ್ರತಿಸ್ಪರ್ಧಿಯಾಗಲು ಹೊಸ ಜನಸಂಖ್ಯೆಗೆ ವಿಭಿನ್ನ ವೈಶಿಷ್ಟ್ಯಗಳು ಅಥವಾ ಅಳವಡಿಕೆಗಳು ಅಗತ್ಯವಿವೆ
```

Confirmed test input (unreviewed):

```text
 ಈ ಹೊಸ ವಾತಾವರಣವು ವಿಭಿನ್ನ ಸಂಪನ್ಮೂಲಗಳು ಮತ್ತು ವಿಭಿನ್ನ ಪ್ರತಿಸ್ಪರ್ಧಿಗಳನ್ನು ಹೊಂದಿದೆ ಹೀಗಾಗಿ ಈ ಹಿಂದೆ ಅಗತ್ಯವಿದ್ದುದಕ್ಕಿಂತ ಸುಸ್ಥಿರ ಪ್ರತಿಸ್ಪರ್ಧಿಯಾಗಲು ಹೊಸ ಜನಸಂಖ್ಯೆಗೆ ವಿಭಿನ್ನ ವೈಶಿಷ್ಟ್ಯಗಳು ಅಥವಾ ಅಳವಡಿಕೆಗಳು ಅಗತ್ಯವಿವೆ
```

Actual Hindi model translation:

```text
इस नए वातावरण में अलग-अलग संसाधन और अलग-अलग प्रतिद्वंद्वी हैं, इस प्रकार नई आबादी के लिए पहले की आवश्यकता की तुलना में एक टिकाऊ प्रतिद्वंद्वी बनने के लिए अलग-अलग विशेषताओं या अनुकूलन की आवश्यकता होती है।
```

Structured warnings:

```json
[
  {
    "code": "quantity_mismatch",
    "message": "Numeric surface values differ; number words or relations may be unsupported.",
    "source_spans": [],
    "target_spans": [
      {
        "start": 119,
        "end": 121,
        "text": "एक",
        "value": "1"
      }
    ],
    "requires_human_review": true
  }
]
```

## fleurs-kn-dev-1601 — baseline

Actual ASR transcript:

```text
 ನೆಲದ ಮೇಲೆ ಇರುವಲ್ಲಿಂದಲೇ ವಾಸನೆಯಿಂದಲೇ ತಿನ್ನುವುದಕ್ಕಾಗಿ ಪ್ರಾಣಿಗಳನ್ನು ಚಿರತೆಗಳು ಹಿಂಬಾಲಿಸುತ್ತವೆ ಮತ್ತು ಕಂಡುಕೊಳ್ಳುತ್ತವೆ ಎಂದು ವಿಜ್ಞಾನಿಗಳು ಚಿಂತಿಸಿದ್ದಾರೆ
```

Confirmed test input (unreviewed):

```text
 ನೆಲದ ಮೇಲೆ ಇರುವಲ್ಲಿಂದಲೇ ವಾಸನೆಯಿಂದಲೇ ತಿನ್ನುವುದಕ್ಕಾಗಿ ಪ್ರಾಣಿಗಳನ್ನು ಚಿರತೆಗಳು ಹಿಂಬಾಲಿಸುತ್ತವೆ ಮತ್ತು ಕಂಡುಕೊಳ್ಳುತ್ತವೆ ಎಂದು ವಿಜ್ಞಾನಿಗಳು ಚಿಂತಿಸಿದ್ದಾರೆ
```

Actual Hindi model translation:

```text
वैज्ञानिकों को चिंता है कि तेंदुए जानवरों का पीछा करते हैं और उन्हें जमीन पर कहीं भी गंध से खाने के लिए पाते हैं।
```

Structured warnings:

```json
[]
```

## fleurs-kn-dev-1519 — baseline

Actual ASR transcript:

```text
 ಅನೇಕ ಸಂದರ್ಭಗಳಲ್ಲಿ ವಿದೇಶದಲ್ಲಿ ಒಂದು ವರ್ಷ ಗ್ಯಾಪ್ ಕೋರ್ಸ್ಗೆ ಸೇರ್ಪಡೆಗೊಳ್ಳುವುದರಿಂದ ನಿಮ್ಮ ತಾಯ್ನಾಡಿನಲ್ಲಿ ಉನ್ನತ ಶಿಕ್ಷಣಕ್ಕೆ ಮರಳುವ ಅವಕಾಶಗಳನ್ನು ಹೆಚ್ಚಿಸಬಹುದು
```

Confirmed test input (unreviewed):

```text
 ಅನೇಕ ಸಂದರ್ಭಗಳಲ್ಲಿ ವಿದೇಶದಲ್ಲಿ ಒಂದು ವರ್ಷ ಗ್ಯಾಪ್ ಕೋರ್ಸ್ಗೆ ಸೇರ್ಪಡೆಗೊಳ್ಳುವುದರಿಂದ ನಿಮ್ಮ ತಾಯ್ನಾಡಿನಲ್ಲಿ ಉನ್ನತ ಶಿಕ್ಷಣಕ್ಕೆ ಮರಳುವ ಅವಕಾಶಗಳನ್ನು ಹೆಚ್ಚಿಸಬಹುದು
```

Actual Hindi model translation:

```text
कई मामलों में विदेश में एक साल के गैप पाठ्यक्रम में दाखिला लेने से आपके गृह देश में उच्च शिक्षा में लौटने के अवसर बढ़ सकते हैं।
```

Structured warnings:

```json
[]
```

## fleurs-kn-dev-1512 — glossary

Actual ASR transcript:

```text
 ಈ ಹೊಸ ವಾತಾವರಣವು ವಿಭಿನ್ನ ಸಂಪನ್ಮೂಲಗಳು ಮತ್ತು ವಿಭಿನ್ನ ಪ್ರತಿಸ್ಪರ್ಧಿಗಳನ್ನು ಹೊಂದಿದೆ ಹೀಗಾಗಿ ಈ ಹಿಂದೆ ಅಗತ್ಯವಿದ್ದುದಕ್ಕಿಂತ ಸುಸ್ಥಿರ ಪ್ರತಿಸ್ಪರ್ಧಿಯಾಗಲು ಹೊಸ ಜನಸಂಖ್ಯೆಗೆ ವಿಭಿನ್ನ ವೈಶಿಷ್ಟ್ಯಗಳು ಅಥವಾ ಅಳವಡಿಕೆಗಳು ಅಗತ್ಯವಿವೆ
```

Confirmed test input (unreviewed):

```text
 ಈ ಹೊಸ ವಾತಾವರಣವು ವಿಭಿನ್ನ ಸಂಪನ್ಮೂಲಗಳು ಮತ್ತು ವಿಭಿನ್ನ ಪ್ರತಿಸ್ಪರ್ಧಿಗಳನ್ನು ಹೊಂದಿದೆ ಹೀಗಾಗಿ ಈ ಹಿಂದೆ ಅಗತ್ಯವಿದ್ದುದಕ್ಕಿಂತ ಸುಸ್ಥಿರ ಪ್ರತಿಸ್ಪರ್ಧಿಯಾಗಲು ಹೊಸ ಜನಸಂಖ್ಯೆಗೆ ವಿಭಿನ್ನ ವೈಶಿಷ್ಟ್ಯಗಳು ಅಥವಾ ಅಳವಡಿಕೆಗಳು ಅಗತ್ಯವಿವೆ
```

Actual Hindi model translation:

```text
इस नए वातावरण में अलग-अलग संसाधन और अलग-अलग प्रतिद्वंद्वी हैं, इस प्रकार नई आबादी के लिए पहले की आवश्यकता की तुलना में एक टिकाऊ प्रतिद्वंद्वी बनने के लिए अलग-अलग विशेषताओं या अनुकूलन की आवश्यकता होती है।
```

Structured warnings:

```json
[
  {
    "code": "quantity_mismatch",
    "message": "Numeric surface values differ; number words or relations may be unsupported.",
    "source_spans": [],
    "target_spans": [
      {
        "start": 119,
        "end": 121,
        "text": "एक",
        "value": "1"
      }
    ],
    "requires_human_review": true
  }
]
```

## fleurs-kn-dev-1601 — glossary

Actual ASR transcript:

```text
 ನೆಲದ ಮೇಲೆ ಇರುವಲ್ಲಿಂದಲೇ ವಾಸನೆಯಿಂದಲೇ ತಿನ್ನುವುದಕ್ಕಾಗಿ ಪ್ರಾಣಿಗಳನ್ನು ಚಿರತೆಗಳು ಹಿಂಬಾಲಿಸುತ್ತವೆ ಮತ್ತು ಕಂಡುಕೊಳ್ಳುತ್ತವೆ ಎಂದು ವಿಜ್ಞಾನಿಗಳು ಚಿಂತಿಸಿದ್ದಾರೆ
```

Confirmed test input (unreviewed):

```text
 ನೆಲದ ಮೇಲೆ ಇರುವಲ್ಲಿಂದಲೇ ವಾಸನೆಯಿಂದಲೇ ತಿನ್ನುವುದಕ್ಕಾಗಿ ಪ್ರಾಣಿಗಳನ್ನು ಚಿರತೆಗಳು ಹಿಂಬಾಲಿಸುತ್ತವೆ ಮತ್ತು ಕಂಡುಕೊಳ್ಳುತ್ತವೆ ಎಂದು ವಿಜ್ಞಾನಿಗಳು ಚಿಂತಿಸಿದ್ದಾರೆ
```

Actual Hindi model translation:

```text
वैज्ञानिकों को चिंता है कि तेंदुए जानवरों का पीछा करते हैं और उन्हें जमीन पर कहीं भी गंध से खाने के लिए पाते हैं।
```

Structured warnings:

```json
[]
```

## fleurs-kn-dev-1519 — glossary

Actual ASR transcript:

```text
 ಅನೇಕ ಸಂದರ್ಭಗಳಲ್ಲಿ ವಿದೇಶದಲ್ಲಿ ಒಂದು ವರ್ಷ ಗ್ಯಾಪ್ ಕೋರ್ಸ್ಗೆ ಸೇರ್ಪಡೆಗೊಳ್ಳುವುದರಿಂದ ನಿಮ್ಮ ತಾಯ್ನಾಡಿನಲ್ಲಿ ಉನ್ನತ ಶಿಕ್ಷಣಕ್ಕೆ ಮರಳುವ ಅವಕಾಶಗಳನ್ನು ಹೆಚ್ಚಿಸಬಹುದು
```

Confirmed test input (unreviewed):

```text
 ಅನೇಕ ಸಂದರ್ಭಗಳಲ್ಲಿ ವಿದೇಶದಲ್ಲಿ ಒಂದು ವರ್ಷ ಗ್ಯಾಪ್ ಕೋರ್ಸ್ಗೆ ಸೇರ್ಪಡೆಗೊಳ್ಳುವುದರಿಂದ ನಿಮ್ಮ ತಾಯ್ನಾಡಿನಲ್ಲಿ ಉನ್ನತ ಶಿಕ್ಷಣಕ್ಕೆ ಮರಳುವ ಅವಕಾಶಗಳನ್ನು ಹೆಚ್ಚಿಸಬಹುದು
```

Actual Hindi model translation:

```text
कई मामलों में विदेश में एक साल के गैप पाठ्यक्रम में दाखिला लेने से आपके गृह देश में उच्च शिक्षा में लौटने के अवसर बढ़ सकते हैं।
```

Structured warnings:

```json
[]
```
