# Lab 06 — FET Bias & Q-Point Analyzer

**ENG29 2121 Engineering Electronics · Lab 06** · ต่อยอดจาก [Lab 05 — JFET Analyzer](https://github.com/B6808372/jfet-analyzer1)

เว็บแอปไฟล์เดียว (`index.html`, ไม่มี dependency ภายนอก) สำหรับวิเคราะห์จุดทำงาน DC (Q-point) ของ **N-channel JFET, d-MOSFET และ e-MOSFET** ครบทั้ง **9 กรณี EE01–EE09** ครอบคลุม **4 รูปแบบไบอัส** (Fixed Bias, Self-Bias, Voltage-Divider Bias, Drain-to-Gate Feedback Bias) พร้อมวงจรไบอัส กราฟ Transfer Characteristic × Bias Line, กราฟ DC Drain Load Line (V<sub>DS</sub>–I<sub>D</sub>), สมการแบบแทนค่า และการตรวจสอบสถานะการทำงานก่อนรับรองผล

![ภาพรวมแอปพลิเคชัน](docs/screenshots/app-overview.jpg)

## วิธีรัน

1. **เปิดไฟล์ตรง ๆ** — ดับเบิลคลิก `index.html` (หรือลากเข้าเบราว์เซอร์) ใช้งานได้ทันที ไม่ต้องติดตั้งหรือ build
2. **ผ่าน local server** (ไม่บังคับ):
   ```powershell
   python -m http.server 8000
   # เปิด http://localhost:8000/
   ```
3. **GitHub Pages** — เมื่อ push โค้ดขึ้น `main` และตั้งค่า Pages เป็น `main / (root)` แล้ว เปิดที่
   <https://b6808372.github.io/FET-Bias-Q-Point-Analysis/>

> ไฟล์ทั้งหมดอยู่ใน `index.html` เดียว: HTML + CSS + inline SVG + โค้ดคำนวณ (`<script id="fet-core">` แยกจาก UI ใน `<script id="fet-ui">`)

## สิ่งที่แอปทำ

- **เลือก preset** ค่าอ้างอิง EE01–EE09 และสถานการณ์สาธิต (Sensitivity / Cutoff / Region ไม่ผ่าน / JFET Forward Bias) หรือเลือกชนิด FET + รูปแบบไบอัสเอง
- **อินพุตมีหน่วยชัดเจน** — V, kΩ, mA, mA/V² (mA·kΩ = V จึงแทนค่าได้ตรงหน่วย) แก้ค่าแล้วอัปเดตผลทันที
- **Schematic SVG** เปลี่ยนตามชนิด FET (JFET / d-MOSFET ช่องต่อเนื่อง / e-MOSFET ช่องขาด) และรูปแบบไบอัส พร้อมค่าองค์ประกอบบนวงจร
- **ผล Q-point** — I<sub>DQ</sub>, V<sub>GSQ</sub>, V<sub>DSQ</sub> + แรงดันโหนด V<sub>G</sub>, V<sub>S</sub>, V<sub>D</sub> + ค่า k + สถานะการทำงานและเหตุผล
- **กราฟ 2 แบบ** — (A) Transfer Characteristic ตัดกับ Bias Line บนแกน V<sub>GS</sub>–I<sub>D</sub> และ (B) DC Drain Load Line บนแกน V<sub>DS</sub>–I<sub>D</sub> โดย Q-point มาจากผลคำนวณชุดเดียวกัน
- **สมการแบบแทนค่า** — สมการอุปกรณ์ → สมการไบอัส → สมการกำลังสอง/การเลือกราก → แรงดันโหนด & การตรวจ Saturation
- **ไม่รายงาน `MODEL_VALID` เมื่อแบบจำลองไม่ผ่าน** — แยก `CUTOFF`, `NOT_VALID · REGION`, `NOT_VALID · FORWARD BIAS`, `INPUT_INVALID` อย่างชัดเจน

## ความครอบคลุม EE01–EE09

ค่าอ้างอิงจากใบงาน (V<sub>DD</sub> = 15 V ทุกกรณี ยกเว้น EE09; R<sub>G</sub> = 1000 kΩ ในวงจรที่มี R<sub>G</sub>)

| กรณี | FET | ไบอัส | ค่าสำคัญ | I<sub>DQ</sub> (mA) | V<sub>GSQ</sub> (V) | V<sub>DSQ</sub> (V) | V<sub>G</sub> (V) | V<sub>S</sub> (V) | V<sub>D</sub> (V) | สถานะ |
|---|---|---|---|---|---:|---:|---:|---:|---:|---|
| EE01 | JFET | Fixed | V<sub>GG</sub> = −2 V, R<sub>D</sub> = 2 kΩ, I<sub>DSS</sub> = 8 mA, V<sub>P</sub> = −4 V | 2.000 | −2.000 | 11.000 | −2.000 | 0.000 | 11.000 | `MODEL_VALID` |
| EE02 | JFET | Self | R<sub>S</sub> = 1 kΩ, R<sub>D</sub> = 2 kΩ | 2.000 | −2.000 | 9.000 | 0.000 | 2.000 | 11.000 | `MODEL_VALID` |
| EE03 | JFET | Divider | R<sub>1</sub> = 400 kΩ, R<sub>2</sub> = 100 kΩ, R<sub>D</sub> = 1 kΩ, R<sub>S</sub> = 1 kΩ | 4.127 | −1.127 | 6.746 | 3.000 | 4.127 | 10.873 | `MODEL_VALID` |
| EE04 | d-MOSFET | Fixed | V<sub>GG</sub> = +1 V, R<sub>D</sub> = 0.5 kΩ, I<sub>DSS</sub> = 8 mA, V<sub>P</sub> = −4 V | 12.500 | 1.000 | 8.750 | 1.000 | 0.000 | 8.750 | `MODEL_VALID` |
| EE05 | d-MOSFET | Self | R<sub>D</sub> = 0.5 kΩ, R<sub>S</sub> = 0.2 kΩ | 4.689 | −0.938 | 11.718 | 0.000 | 0.938 | 12.656 | `MODEL_VALID` |
| EE06 | d-MOSFET | Divider | R<sub>S</sub> = 0.2 kΩ, R<sub>1</sub> = 400 kΩ, R<sub>2</sub> = 100 kΩ | 11.266 | 0.747 | 7.114 | 3.000 | 2.253 | 9.367 | `MODEL_VALID` |
| EE07 | e-MOSFET | Fixed | V<sub>GG</sub> = 4 V, R<sub>D</sub> = 2 kΩ, V<sub>T</sub> = 2 V, K = 1 mA/V² | 4.000 | 4.000 | 7.000 | 4.000 | 0.000 | 7.000 | `MODEL_VALID` |
| EE08 | e-MOSFET | Divider | K = 0.5 mA/V², R<sub>S</sub> = 0.5 kΩ, R<sub>D</sub> = 2 kΩ, R<sub>1</sub> = 200 kΩ, R<sub>2</sub> = 100 kΩ | 2.000 | 4.000 | 10.000 | 5.000 | 1.000 | 11.000 | `MODEL_VALID` |
| EE09 | e-MOSFET | Feedback | V<sub>DD</sub> = 12 V, R<sub>D</sub> = 2 kΩ, V<sub>T</sub> = 2 V, K = 1 mA/V² | 4.000 | 4.000 | 4.000 | 4.000 | 0.000 | 4.000 | `MODEL_VALID` |

> ตัวเลขในตารางปัดเป็น 3 ตำแหน่งตามที่แสดงใน UI (ค่าเต็มแสดงใน [docs/validation.md](docs/validation.md))

กราฟและสมการของ EE02:

![กราฟ EE02](docs/screenshots/ee02-graphs.jpg)
![สมการ EE02](docs/screenshots/ee02-equations.jpg)

### ภาพหน้าจอเต็มหน้าจอเว็บ (Full-page) — EE01–EE09

ภาพจากแอปจริง เลือก preset ตามกรณี EE01–EE09 (viewport 978 px, เห็นทั้งหน้าตั้งแต่ส่วนหัวจนถึงส่วนท้าย: วงจร, ผล Q-point, กราฟ A/B, สมการ, หลักการ และ footer)

| กรณี | ภาพเต็มหน้า | กรณี | ภาพเต็มหน้า | กรณี | ภาพเต็มหน้า |
|---|---|---|---|---|---|
| EE01 | [ee01-full.jpg](docs/screenshots/ee01-full.jpg) | EE04 | [ee04-full.jpg](docs/screenshots/ee04-full.jpg) | EE07 | [ee07-full.jpg](docs/screenshots/ee07-full.jpg) |
| EE02 | [ee02-full.jpg](docs/screenshots/ee02-full.jpg) | EE05 | [ee05-full.jpg](docs/screenshots/ee05-full.jpg) | EE08 | [ee08-full.jpg](docs/screenshots/ee08-full.jpg) |
| EE03 | [ee03-full.jpg](docs/screenshots/ee03-full.jpg) | EE06 | [ee06-full.jpg](docs/screenshots/ee06-full.jpg) | EE09 | [ee09-full.jpg](docs/screenshots/ee09-full.jpg) |

![EE01 full page](docs/screenshots/ee01-full.jpg)

## สถานการณ์สาธิต (Parameter Study & Model Limits)

เลือกได้จากช่อง **"ชุดค่าอ้างอิง / สถานการณ์สาธิต"** ในแอป หรือแก้ค่าอินพุตเอง

| สถานการณ์ | วิธีจำลอง | ผลลัพธ์ | สถานะ |
|---|---|---|---|
| **Sensitivity: ปรับ R<sub>S</sub>** | EE02 → เปลี่ยน R<sub>S</sub> จาก 1 เป็น 2 kΩ | I<sub>D</sub> = 1.219 mA, V<sub>GS</sub> = −2.438 V, V<sub>DS</sub> = 10.123 V, V<sub>S</sub> = 2.438 V, V<sub>D</sub> = 12.562 V | `MODEL_VALID` |
| **Cutoff** | EE07 → ตั้ง V<sub>GG</sub> = 1 V (< V<sub>T</sub> = 2 V) | I<sub>D</sub> = 0 mA, V<sub>GS</sub> = 1 V, V<sub>DS</sub> = 15 V, V<sub>G</sub> = 1 V, V<sub>S</sub> = 0 V, V<sub>D</sub> = 15 V | `CUTOFF` |
| **Region ไม่ผ่าน** | EE02 → ตั้ง V<sub>DD</sub> = 6 V | สมการให้ I<sub>D</sub> = 2 mA, V<sub>GS</sub> = −2 V, V<sub>S</sub> = 2 V, V<sub>D</sub> = 2 V → V<sub>DS</sub> = 0 V แต่ต้องได้ V<sub>DS</sub> ≥ V<sub>GS</sub> − V<sub>P</sub> = 2 V | `NOT_VALID · REGION` |
| **JFET Forward Bias** (เสริม) | EE03 → ตั้ง R<sub>2</sub> = 800 kΩ | V<sub>G</sub> = 10 V, V<sub>GS</sub> = +0.385 V (> 0 V), I<sub>D</sub> = 9.615 mA, V<sub>DS</sub> = −4.230 V | `NOT_VALID · FORWARD BIAS` |

| Cutoff (EE07, V<sub>GG</sub> = 1 V) | Region ไม่ผ่าน (EE02, V<sub>DD</sub> = 6 V) | Forward Bias (EE03, R<sub>2</sub> = 800 kΩ) |
|---|---|---|
| ![Cutoff result](docs/screenshots/cutoff-result.jpg) | ![Region result](docs/screenshots/region-result.jpg) | ![Forward bias result](docs/screenshots/forward-bias-result.jpg) |
| ![Cutoff graphs](docs/screenshots/cutoff-graphs.jpg) | ![Region graphs](docs/screenshots/region-graphs.jpg) | ![Forward bias graphs](docs/screenshots/forward-bias-graphs.jpg) |

## กติกาการตัดสินสถานะ (เรียงตามลำดับความสำคัญ)

| ลำดับ | สถานะที่แสดง | เงื่อนไข | ความหมาย |
|---:|---|---|---|
| 1 | `INPUT_INVALID` | ค่าว่าง/ไม่ใช่ตัวเลข, V<sub>DD</sub> ≤ 0, R ≤ 0 (ทุกตัวที่ใช้), I<sub>DSS</sub> ≤ 0, V<sub>P</sub> ≥ 0 (JFET/d-MOSFET), V<sub>T</sub> ≤ 0 หรือ K ≤ 0 (e-MOSFET), หรือชนิด FET/รูปแบบไบอัสที่ไม่อยู่ในขอบเขต | ไม่คำนวณต่อ, ไฮไลต์ช่องอินพุตที่ผิดเป็นสีแดง |
| 2 | `CUTOFF` | a − V<sub>t</sub> ≤ 0 โดย a = ค่าคงที่ของ Bias Line และ V<sub>t</sub> = V<sub>P</sub> หรือ V<sub>T</sub> | อุปกรณ์ไม่นำกระแส: I<sub>D</sub> = 0, V<sub>GS</sub> = a, V<sub>DS</sub> = V<sub>DD</sub> − 0 (ถ้าไม่มี R<sub>S</sub>) — เป็นจุดทำงานที่ถูกต้องตามแบบจำลอง ไม่ใช่ error |
| 3 | `NOT_VALID · FORWARD BIAS` | JFET และ V<sub>GS</sub> > 0 V | Gate–Channel ของ N-JFET ไบอัสตรง นอกขอบเขต Shockley ของใบงาน — **ไม่รับรองผล** (แม้ V<sub>DS</sub> จะผ่าน Saturation ก็ตาม) |
| 4 | `NOT_VALID · REGION` | V<sub>DS</sub> < V<sub>GS</sub> − V<sub>t</sub> − 10⁻⁹ (รวมกรณี V<sub>DS</sub> ติดลบ) | สมการ Shockley/square-law ใช้ได้ในย่าน Saturation เท่านั้น จึง **ไม่รับรองผล** |
| 5 | `NO_VALID_ROOT` | กรณี m > 0 แล้วรากที่เลือกไม่เกิน V<sub>t</sub> (guard ทางคณิตศาสตร์) | ไม่มีรากทางกายภาพ — ในทางคณิตศาสตร์เมื่อ a > V<sub>t</sub> จะได้ D = 1 + 4mk(a − V<sub>t</sub>) > 0 และรากมากกว่า V<sub>t</sub> เสมอ จึงไม่เกิดกับอินพุตที่ผ่านการตรวจสอบ |
| 6 | `MODEL_VALID` | ผ่านทุกเงื่อนไขข้างต้น และ V<sub>DS</sub> ≥ V<sub>GS</sub> − V<sub>t</sub> | Q-point อยู่ในย่าน Saturation — รับรองผล |

**หลักประกัน:** `MODEL_VALID` จะแสดงก็ต่อเมื่ออุปกรณ์นำกระแส, JFET ไม่ถูกไบอัสตรง (V<sub>GS</sub> ≤ 0) และ V<sub>DS</sub> ≥ V<sub>GS</sub> − V<sub>t</sub> จริงเท่านั้น

## แบบจำลองและข้อจำกัด

- **DC อุดมคติ:** I<sub>G</sub> ≈ 0 ⇒ R<sub>G</sub> ไม่มีผลต่อ Q-point (แรงดันตกคร่อม R<sub>G</sub> = 0); ไม่คิดความต้านทานภายในแหล่งจ่าย, กระแสไฟรั่ว, breakdown, อุณหภูมิ หรือ channel-length modulation
- **JFET / d-MOSFET:** I<sub>D</sub> = I<sub>DSS</sub>(1 − V<sub>GS</sub>/V<sub>P</sub>)² = k(V<sub>GS</sub> − V<sub>P</sub>)², k = I<sub>DSS</sub>/V<sub>P</sub>², V<sub>P</sub> < 0; นำกระแสเมื่อ V<sub>GS</sub> > V<sub>P</sub>
  - JFET: รับรองเฉพาะ V<sub>P</sub> ≤ V<sub>GS</sub> ≤ 0
  - d-MOSFET: ทำงานได้ทั้ง V<sub>GS</sub> ลบ, ศูนย์ และบวก (V<sub>GS</sub> > V<sub>P</sub>) จึงไม่ถือว่า V<sub>GS</sub> > 0 เป็น error
- **e-MOSFET:** I<sub>D</sub> = K(V<sub>GS</sub> − V<sub>T</sub>)² เมื่อ V<sub>GS</sub> > V<sub>T</sub> (V<sub>T</sub> > 0), k = K
- **Bias Line:** V<sub>GS</sub> = a − m·I<sub>D</sub> โดย Fixed: a = V<sub>GG</sub>, m = 0 · Self: a = 0, m = R<sub>S</sub> · Divider: a = V<sub>DD</sub>R<sub>2</sub>/(R<sub>1</sub>+R<sub>2</sub>), m = R<sub>S</sub> · Feedback: a = V<sub>DD</sub>, m = R<sub>D</sub> (โดย V<sub>G</sub> ≈ V<sub>D</sub>)
- **Find Q:** เมื่อ m > 0 แทน V<sub>GS</sub> = a − m·I<sub>D</sub> ในสมการอุปกรณ์ได้สมการกำลังสอง `m·k·VGS² + (1 − 2·m·k·Vt)·VGS + (m·k·Vt² − a) = 0` เลือกรากที่มากกว่า V<sub>t</sub> (รากอีกตัวอยู่ต่ำกว่า V<sub>t</sub> และถูกตัดทิ้ง) เมื่อ m = 0 ได้ V<sub>GS</sub> = a โดยตรง
- **โหนด:** V<sub>S</sub> = I<sub>D</sub>R<sub>S</sub>, V<sub>D</sub> = V<sub>DD</sub> − I<sub>D</sub>R<sub>D</sub>, V<sub>DS</sub> = V<sub>D</sub> − V<sub>S</sub>
- **หน่วย:** V, mA, kΩ และ mA/V² ทำให้ mA·kΩ = V โดยไม่ต้องแปลงหน่วย
- **นอกขอบเขต:** ไม่ได้จำลองย่าน Ohmic/Triode, Breakdown, การสวิงสัญญาณ (AC), หรือความร้อนของอุปกรณ์ — กรณีไม่อยู่ใน Saturation โปรแกรมจะแสดงค่าที่แก้ได้แต่ติดป้าย **"ยังไม่รับรองผล"**

## การตรวจสอบความถูกต้อง

```powershell
python tests/verify_math.py
```

`tests/verify_math.py` เป็นตัวตรวจสอบ **อิสระจาก JavaScript** (ไม่เรียก solver ใน `index.html`): แก้สมการอุปกรณ์ + Bias Line ด้วยวิธี bisection ในภาษา Python แล้วเทียบกับรากจากสมการกำลังสอง ตรวจ KVL/แรงดันโหนด/เงื่อนไข Saturation และเทียบผลกับเอาต์พุตจริงของ `solveCircuit` ที่บันทึกจากเบราว์เซอร์ (`tests/js_results.json`)

ผลล่าสุด (2026-12-22):

```text
[1] Reference cases EE01–EE09 ............ ผ่านทั้ง 9 กรณี (ID, VGS, VDS, VG, VS, VD ตรงตามตาราง)
[2] Demo scenarios + boundary cases ....... ผ่าน 14 กรณี (Cutoff 6 แบบ, Region ไม่ผ่าน, Forward bias, d-MOSFET VGS > 0 ใช้ได้)
[3] Input validation contract ............. ปฏิเสธ 23 อินพุตไม่ถูกต้องพร้อมชี้ช่องผิดถูกต้อง
[4] Randomised property tests ............. 135 วงจร ครอบคลุม 9 device/bias combinations (valid 68, cutoff 13, not_saturation 43, forward_bias 11)
[5] JS ↔ Python cross-check ............... 181 วงจร (JS จากหน้าเว็บจริง vs Python อิสระ): ตรงกันทั้งหมด
ALL PASSED — 2829 checks
```

รายละเอียดการคำนวณมือ สมการที่ใช้ และตารางผลตรวจทั้งหมดอยู่ใน [docs/validation.md](docs/validation.md)

## โครงสร้างโปรเจกต์

```text
FET-Bias-Q-Point-Analysis/
├── index.html                  # ทั้งแอป (HTML + CSS + SVG + fet-core solver + fet-ui)
├── README.md
├── docs/
│   ├── design.md               # mapping โจทย์, สถาปัตยกรรม, สัญญา solver/status/พารามิเตอร์
│   ├── validation.md           # หลักฐานทางวิศวกรรม: สมการ, ผล 9 กรณี, sensitivity, model limits
│   └── screenshots/            # ภาพหลักฐานจากแอปจริง
└── tests/
    ├── verify_math.py          # ตัวตรวจสอบอิสระ (Python, ไม่ใช้ dependency ภายนอก)
    └── js_results.json         # ผลจาก solveCircuit ในเบราว์เซอร์จริง (181 วงจร) สำหรับ cross-check
```

## เอกสารเพิ่มเติม

- [docs/design.md](docs/design.md) — ความต้องการของใบงาน → ฟีเจอร์, สถาปัตยกรรม, สมการกลาง, ลำดับการตัดสินสถานะ, validation contract, แผนการทดสอบ
- [docs/validation.md](docs/validation.md) — งานคำนวณอย่างละเอียด (≥ 3 ตระกูลอุปกรณ์), ผลที่สังเกตได้จากแอป, การศึกษา sensitivity, หลักฐาน Cutoff / Region / Forward bias, ข้อจำกัดของแบบจำลอง

## Rubric → หลักฐาน

| เกณฑ์ | คะแนน | หลักฐานในโปรเจกต์ |
|---|---:|---|
| Coverage: EE01–EE09 ครบ 3 ชนิด FET และ 4 รูปแบบไบอัส | 2 | ตารางด้านบน, preset EE01–EE09 ในแอป, schematic แยกตามชนิด FET/ไบอัส |
| Q-point, สมการ และหน่วยถูกต้อง | 3 | สมการในแอป, [docs/validation.md](docs/validation.md), `tests/verify_math.py` (2829 checks, 181 วงจร JS ↔ Python ตรงกัน) |
| กราฟ Transfer Characteristic × Bias Line และ DC Drain Load Line กับ Q-point | 2 | กราฟ A/B ในแอปจากผลคำนวณชุดเดียวกัน + ภาพ `docs/screenshots/*-graphs.jpg` |
| Parameter Study / Validity (Cutoff, Region ไม่ผ่าน, Forward bias, INPUT_INVALID) | 2 | สถานการณ์สาธิต, ลำดับการตัดสินสถานะ, `tests/verify_math.py` ส่วน [2]–[4] |
| การสาธิตและอธิบาย | 1 | README + `docs/design.md` + `docs/validation.md` + ภาพหน้าจอแอปจริง |

## อ้างอิง

- ใบงาน Lab 06 — FET Bias และ Q-Point Analyzer (ENG29 2121)
- [Lab 05 — JFET Analyzer (B6808372/jfet-analyzer1)](https://github.com/B6808372/jfet-analyzer1)
