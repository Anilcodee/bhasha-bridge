# Recorded Kannada CPU CTC evaluation

Status: `real_inference_completed`. Scored 3/3 clips.

| Clip | Audio (s) | Load (s) | Inference (s) | WER | CER |
| --- | ---: | ---: | ---: | ---: | ---: |
| fleurs-kn-dev-1512 | 23.58 | 22.882 | 2.222 | 9.09% | 1.13% |
| fleurs-kn-dev-1601 | 12.78 | 0.000 | 0.999 | 7.14% | 2.29% |
| fleurs-kn-dev-1519 | 11.70 | 0.000 | 0.858 | 21.43% | 1.53% |

Micro WER: 12.00%; micro CER: 1.59%.
Mean inference: 1.360 s; aggregate inference/audio ratio: 0.085.

Peak process RSS: 1682.36 MiB (Linux ru_maxrss).

NFC + casefold + whitespace collapse; punctuation/digits/combining marks retained. CER excludes whitespace and counts code points.

Publisher reference transcripts; no independent native adjudication. Tiny general-domain development sample, not a clinical or held-out benchmark.

## fleurs-kn-dev-1512

Reference:

```text
ಈ ಹೊಸ ವಾತಾವರಣವು ವಿಭಿನ್ನ ಸಂಪನ್ಮೂಲಗಳು ಮತ್ತು ವಿಭಿನ್ನ ಪ್ರತಿಸ್ಫರ್ಧಿಗಳನ್ನು ಹೊಂದಿದೆ ಹೀಗಾಗಿ ಈ ಹಿಂದೆ ಅಗತ್ಯವಿದ್ದುದಕ್ಕಿಂತ ಸುಸ್ಥಿರ ಪ್ರತಿಸ್ಫರ್ಧಿಯಾಗಲು ಹೊಸ ಜನಸಂಖ್ಯೆಗೆ ವಿಭಿನ್ನ ವೈಶಿಷ್ಟ್ಯಗಳು ಅಥವಾ ಅಳವಡಿಕೆಗಳು ಅಗತ್ಯವಿವೆ
```

Actual model output (including leading whitespace):

```text
 ಈ ಹೊಸ ವಾತಾವರಣವು ವಿಭಿನ್ನ ಸಂಪನ್ಮೂಲಗಳು ಮತ್ತು ವಿಭಿನ್ನ ಪ್ರತಿಸ್ಪರ್ಧಿಗಳನ್ನು ಹೊಂದಿದೆ ಹೀಗಾಗಿ ಈ ಹಿಂದೆ ಅಗತ್ಯವಿದ್ದುದಕ್ಕಿಂತ ಸುಸ್ಥಿರ ಪ್ರತಿಸ್ಪರ್ಧಿಯಾಗಲು ಹೊಸ ಜನಸಂಖ್ಯೆಗೆ ವಿಭಿನ್ನ ವೈಶಿಷ್ಟ್ಯಗಳು ಅಥವಾ ಅಳವಡಿಕೆಗಳು ಅಗತ್ಯವಿವೆ
```

## fleurs-kn-dev-1601

Reference:

```text
ನೆಲದ ಮೇಲೆ ಇರುವಲ್ಲಿಂದಲೇ ವಾಸನೆಯಿಂದಲೇ ತಿನ್ನುವುದಕ್ಕಾಗಿ ಪ್ರಾಣಿಗಳನ್ನು ಬಲಿ ಚಿರತೆಗಳು ಹಿಂಬಾಲಿಸುತ್ತವೆ ಮತ್ತು ಕಂಡುಕೊಳ್ಳುತ್ತವೆ ಎಂದು ವಿಜ್ಞಾನಿಗಳು ಚಿಂತಿಸಿದ್ದಾರೆ
```

Actual model output (including leading whitespace):

```text
 ನೆಲದ ಮೇಲೆ ಇರುವಲ್ಲಿಂದಲೇ ವಾಸನೆಯಿಂದಲೇ ತಿನ್ನುವುದಕ್ಕಾಗಿ ಪ್ರಾಣಿಗಳನ್ನು ಚಿರತೆಗಳು ಹಿಂಬಾಲಿಸುತ್ತವೆ ಮತ್ತು ಕಂಡುಕೊಳ್ಳುತ್ತವೆ ಎಂದು ವಿಜ್ಞಾನಿಗಳು ಚಿಂತಿಸಿದ್ದಾರೆ
```

## fleurs-kn-dev-1519

Reference:

```text
ಅನೇಕ ಸಂದರ್ಭಗಳಲ್ಲಿ ವಿದೇಶದಲ್ಲಿ ಒಂದು ವರ್ಷ-ಗ್ಯಾಪ್ ಕೋರ್ಸ್‌ಗೆ ಸೇರ್ಪಡೆಗೊಳ್ಳುವುದರಿಂದ ನಿಮ್ಮ ತಾಯ್ನಾಡಿನಲ್ಲಿ ಉನ್ನತ ಶಿಕ್ಷಣಕ್ಕೆ ಮರಳುವ ಅವಕಾಶಗಳನ್ನು ಹೆಚ್ಚಿಸಬಹುದು
```

Actual model output (including leading whitespace):

```text
 ಅನೇಕ ಸಂದರ್ಭಗಳಲ್ಲಿ ವಿದೇಶದಲ್ಲಿ ಒಂದು ವರ್ಷ ಗ್ಯಾಪ್ ಕೋರ್ಸ್ಗೆ ಸೇರ್ಪಡೆಗೊಳ್ಳುವುದರಿಂದ ನಿಮ್ಮ ತಾಯ್ನಾಡಿನಲ್ಲಿ ಉನ್ನತ ಶಿಕ್ಷಣಕ್ಕೆ ಮರಳುವ ಅವಕಾಶಗಳನ್ನು ಹೆಚ್ಚಿಸಬಹುದು
```
