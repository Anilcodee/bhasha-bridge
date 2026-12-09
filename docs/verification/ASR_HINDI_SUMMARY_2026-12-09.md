# Recorded Hindi CPU CTC evaluation

Status: `real_inference_completed`. Scored 3/3 clips.

| Clip | Audio (s) | Load (s) | Inference (s) | WER | CER |
| --- | ---: | ---: | ---: | ---: | ---: |
| fleurs-hi-dev-1573 | 22.68 | 51.241 | 2.298 | 5.71% | 1.57% |
| fleurs-hi-dev-1532 | 14.64 | 0.000 | 1.278 | 27.59% | 12.39% |
| fleurs-hi-dev-1609 | 9.48 | 0.000 | 0.855 | 25.00% | 23.81% |

Micro WER: 18.18%; micro CER: 11.11%.
Mean inference: 1.477 s; aggregate inference/audio ratio: 0.095.

Peak process RSS: 1650.54 MiB (Linux ru_maxrss).

NFC + casefold + whitespace collapse; punctuation/digits/combining marks retained. CER excludes whitespace and counts code points.

Publisher reference transcripts; no independent native adjudication. Tiny general-domain development sample, not a clinical or held-out benchmark.

## fleurs-hi-dev-1573

Reference:

```text
आम तौर पर सैटेलाइट फोन को मोबाइल फोन के स्थान पर उपयोग नहीं किया जा सकता है क्योंकि सैटेलाइट फोन से कॉल करने के लिए आपको उपग्रह की रेखा पर घर के बाहर रहना पड़ेगा
```

Actual model output (including leading whitespace):

```text
 आम तौर पर सैटेलाइट फ़ोन का मोबाइल फोन के स्थान पर उपयोग नहीं किया जा सकता है क्योंकि सैटेलाइट फोन से कॉल करने के लिए आपको उपग्रह की रेखा पर घर के बाहर रहना पड़ेगा
```

## fleurs-hi-dev-1532

Reference:

```text
बाबा श्याम को छप्पन भोग हिंदू धर्म में 56 अलग-अलग खाद्य पदार्थ जैसे मिठाई फल मेवा व्यंजन आदि जो देवता को चढ़ाए जाते हैं की 108 थाली परोसी गईं
```

Actual model output (including leading whitespace):

```text
 बाबा श्याम को छप्पन बोग हिंदू धर्म में छप्पन अलग अलग खाद्य पदार्थ जैसे मिठाई फल मेवा व्यंजन आदि जो देवता को चढ़ाए जाते हैं की एक सौ आठ थाली परोसी गई
```

## fleurs-hi-dev-1609

Reference:

```text
रॉबिन उथप्पा ने केवल 41 गेंदों में 11 चौकों और 2 छक्कों की मदद से 70 रन बना कर पारी का सर्वोच्च स्कोर बनाया
```

Actual model output (including leading whitespace):

```text
 रॉबिन उथप्पा ने केवल इकतालीस गेंदों में ग्यारह चौकों और दो छक्कों की मदद से सत्तर रन बनाकर पारी का सर्वोच्च स्कोर बनाया
```
