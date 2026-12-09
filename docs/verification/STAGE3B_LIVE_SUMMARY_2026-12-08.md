# Recorded Stage 3B speech-to-Hindi results

Real pretrained outputs from licensed Google FLEURS Kannada audio. All translations remain unreviewed; explicit confirmation actions in these runs were programmatic technical tests, not native/clinical judgments. Human review time is excluded.

| Clip | Mode | Audio s | Preprocess s | ASR load s | ASR inference s | MT load s | MT inference s | Processing wall s |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fleurs-kn-dev-1512 | baseline | 23.58 | 1.083 | 0.000 | 4.127 | 0.000 | 12.588 | 17.832 |
| fleurs-kn-dev-1601 | baseline | 12.78 | 0.593 | 0.000 | 2.140 | 0.000 | 6.441 | 9.222 |
| fleurs-kn-dev-1519 | baseline | 11.70 | 0.556 | 0.000 | 2.000 | 0.000 | 22.274 | 24.854 |

3 technical turns, 3 distinct clips. ASR micro WER 12.00%; CER 1.59%. Repeated modes are not additional independent clips.

Peak sampled combined process RSS: 3006.89 MiB.
Minimum sampled WSL available RAM: 5026.50 MiB of 7607.87 MiB.

100 ms simultaneous /proc statm RSS sum of live Flask and ASR worker; shared pages counted twice, launcher/client excluded; MemAvailable includes all WSL processes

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
    "requires_human_review": true,
    "source_spans": [],
    "target_spans": [
      {
        "end": 121,
        "start": 119,
        "text": "एक",
        "value": "1"
      }
    ]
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
