# Lab 06 — Validation & Engineering Evidence

เอกสารนี้รวบรวม **หลักฐานทางวิศวกรรม** ของ Lab 06: งานคำนวณมืออย่างละเอียด (ครบทั้ง 3 ตระกูลอุปกรณ์), ผลที่แอปแสดงจริงสำหรับ EE01–EE09, การศึกษา sensitivity, หลักฐาน Cutoff / Region ไม่ผ่าน / Forward bias / Input Invalid, ความสอดคล้องของกราฟ และผลการตรวจสอบอัตโนมัติ

- วันที่ตรวจ: 2026-12-22
- สภาพแวดล้อม: Windows, Python 3.15.2, Chromium (เปิด `index.html` โดยตรงและผ่าน local HTTP server)
- ไฟล์ที่ใช้ตรวจ: `index.html`, `tests/verify_math.py`, `tests/js_results.json`
- ภาพหน้าจอจากแอปจริง: `docs/screenshots/`

---

## 1. สรุปผลการตรวจ

| รายการ | ผล |
|---|---|
| `python tests/verify_math.py` | **ALL PASSED — 2829 checks** |
| EE01–EE09 | ผ่านทั้ง 9 กรณี: ค่า I<sub>DQ</sub>, V<sub>GSQ</sub>, V<sub>DSQ</sub>, V<sub>G</sub>, V<sub>S</sub>, V<sub>D</sub> ตรงกับตารางอ้างอิง และสถานะ `MODEL_VALID` ทั้ง 9 |
| ความสอดคล้องสมการอุปกรณ์ (device law) | residual ≤ 1e-7·scale ทุกวงจร (Shockley: JFET/d-MOSFET, Square-law: e-MOSFET) |
| ความสอดคล้องสมการไบอัส `VGS = a − m·ID` | residual ≤ 1e-7·scale ทุกวงจร |
| KVL / แรงดันโหนด | V<sub>S</sub> = I<sub>D</sub>R<sub>S</sub>, V<sub>D</sub> = V<sub>DD</sub> − I<sub>D</sub>R<sub>D</sub>, V<sub>DS</sub> = V<sub>D</sub> − V<sub>S</sub> = V<sub>DD</sub> − I<sub>D</sub>(R<sub>D</sub>+R<sub>S</sub>) ตรงทุกวงจร (tolerance 1e-12) |
| Demo scenarios | 4/4 ตรงตามคาด: RS 1→2 kΩ (`valid`), V<sub>GG</sub>=1 V (`cutoff`), V<sub>DD</sub>=6 V (`not_saturation`), R<sub>2</sub>=800 kΩ (`forward_bias`) |
| กรณีขอบเขตเพิ่มเติม | 10/10 ผ่าน (Cutoff 6 แบบ, Region ไม่ผ่านรวม V<sub>DS</sub> < 0, JFET forward bias, d-MOSFET V<sub>GS</sub> > 0 ใช้ได้, Self-bias R<sub>S</sub> สูงมากไม่ cutoff) |
| Input validation | 23/23 อินพุตไม่ถูกต้องถูกปฏิเสธพร้อม `errorKey` ตรงช่อง |
| Randomised property tests | 135 วงจร ครอบคลุม 9 คู่ device/bias: `valid` 68, `cutoff` 13, `not_saturation` 43, `forward_bias` 11 — ผ่านทุกการตรวจ |
| JS ↔ Python cross-check | 181 วงจร (ผลจริงของ `solveCircuit` ในเบราว์เซอร์ vs โมเดล Python อิสระ): **ตรงกันทั้งหมด 0 mismatch** |
| ตรวจ UI ในเบราว์เซอร์ | 13 preset: ไม่มี `NaN`/`undefined`, ไม่มี console error, กราฟ A/B มี Q marker ทุก preset, สมการครบ 4 การ์ด; ทดสอบแก้ค่า/ลบช่อง/เปลี่ยนชนิด FET แล้วผลอัปเดตถูกต้อง |

ภาพรวมแอป (EE02):

![App overview](screenshots/app-overview.jpg)

---

## 2. วิธีการตรวจสอบ

1. **โมเดลอิสระใน Python (`tests/verify_math.py`)** — ไม่เรียกใช้โค้ด JavaScript เลย:
   - ตรวจ validation และแก้สมการด้วย **bisection 200 ขั้น** บน `f(VGS) = k(VGS−Vt)² + (VGS−a)/m` ในช่วง `[Vt, a]` (f(Vt) < 0, f(a) > 0 เมื่อ a > Vt)
   - ตรวจสอบไขว้กับรากจากสมการกำลังสอง `A·VGS² + B·VGS + C = 0` และตรวจว่ารากที่ตัดทิ้งอยู่ ≤ Vt
   - ตรวจ device law, bias line, KVL, โหนด, เงื่อนไข Saturation และลำดับการตัดสินสถานะ
   - ตรวจว่า `REF_CASES`/`DEMOS` ใน `index.html` ตรงกับข้อมูลวงจรที่ใช้ทดสอบ (กันข้อมูล preset คลาดเคลื่อน)
2. **บันทึกผลจาก `solveCircuit` ตัวจริงในเบราว์เซอร์ (`tests/js_results.json`)** — รัน 181 วงจร (9 ref + 4 demos + 10 extra + 23 invalid + 135 random) ในหน้าเว็บจริง แล้วให้ Python เทียบค่าทุกฟิลด์กับโมเดลอิสระ
3. **ตรวจหน้าเว็บจริงด้วยเบราว์เซอร์** — เปลี่ยน preset ทั้ง 13 รายการและทดสอบ interaction ผ่าน DOM พร้อมจับภาพหน้าจอ

---

## 3. งานคำนวณอย่างละเอียด (อย่างน้อย 3 ตระกูลอุปกรณ์)

หน่วยที่ใช้ตลอด: V, mA, kΩ, mA/V² → `mA × kΩ = V`

### 3.1 ตระกูล JFET — EE02 Self-Bias (Shockley + สมการกำลังสอง)

พารามิเตอร์: V<sub>DD</sub> = 15 V, R<sub>D</sub> = 2 kΩ, R<sub>S</sub> = 1 kΩ, R<sub>G</sub> = 1000 kΩ, I<sub>DSS</sub> = 8 mA, V<sub>P</sub> = −4 V

1. **Device:** `k = IDSS/VP² = 8/(−4)² = 0.5 mA/V²` → `ID = 0.5(VGS + 4)²`
2. **Bias:** Gate อ้างกราวด์ผ่าน R<sub>G</sub> และ I<sub>G</sub> ≈ 0 → V<sub>G</sub> = 0; `VGS = −ID·RS = −ID` → `ID = −VGS`
3. **แทนค่า:**
   ```text
   −VGS = 0.5(VGS + 4)²
   0.5VGS² + 5VGS + 8 = 0
   A = m·k = 1·0.5 = 0.5
   B = 1 − 2·m·k·VP = 1 − 2·1·0.5·(−4) = 5
   C = m·k·VP² − a = 1·0.5·16 − 0 = 8
   D = B² − 4AC = 25 − 16 = 9   (หรือ D = 1 + 4mk(a−VP) = 1 + 4·0.5·4 = 9)
   VGS = (−B + √D)/(2A) = (−5 + 3)/1 = −2 V      ← รากที่เลือก (VGS > VP = −4)
   VGS = (−B − √D)/(2A) = (−5 − 3)/1 = −8 V      ← ตัดทิ้ง (< VP, อุปกรณ์ไม่นำกระแส)
   ```
4. **กระแสและโหนด:** `ID = 0.5(−2 + 4)² = 2 mA`; `VS = 2×1 = 2 V`; `VD = 15 − 2×2 = 11 V`; `VDS = 11 − 2 = 9 V`
5. **ตรวจ Saturation:** `VDS ≥ VGS − VP` → `9 V ≥ −2 − (−4) = 2 V` ✓ → **MODEL_VALID**
6. **ตรวจ Drain Load Line:** `VDS = 15 − ID(2+1) = 15 − 3ID`; ที่ ID = 2 mA → V<sub>DS</sub> = 9 V ✓; จุดตัดแกน (0 V, 5 mA), (15 V, 0 mA)
7. **อธิบายกราฟ:** เส้น Bias `ID = −VGS/1` ผ่าน (−4 V, 4 mA), (−2 V, 2 mA), (0 V, 0 mA) ตัด Shockley ที่ Q = (−2 V, 2 mA) — ตรงกับกราฟ A; Q อยู่บนเส้นโหลดที่ (9 V, 2 mA) — ตรงกับกราฟ B

![EE02 graphs](screenshots/ee02-graphs.jpg)
![EE02 equations](screenshots/ee02-equations.jpg)

### 3.2 ตระกูล JFET — EE03 Voltage-Divider Bias (V<sub>G</sub> ≠ V<sub>GS</sub>)

พารามิเตอร์: V<sub>DD</sub> = 15 V, R<sub>D</sub> = 1 kΩ, R<sub>S</sub> = 1 kΩ, R<sub>1</sub> = 400 kΩ, R<sub>2</sub> = 100 kΩ, I<sub>DSS</sub> = 8 mA, V<sub>P</sub> = −4 V

1. **Divider:** `VG = VDD·R2/(R1+R2) = 15×100/(400+100) = 3 V` (I<sub>G</sub> ≈ 0)
2. **Bias:** `VGS = VG − ID·RS = 3 − ID`; `k = 0.5 mA/V²`, `ID = 0.5(VGS + 4)²`
3. **แทนค่า:**
   ```text
   0.5VGS² + 5VGS + (8 − 3) = 0
   0.5VGS² + 5VGS + 5 = 0  ⇔  VGS² + 10VGS + 10 = 0
   VGS = −5 ± √15  →  −1.127017 V (เลือก)  หรือ  −8.872983 V (ตัดทิ้ง)
   ```
4. **กระแสและโหนด:** `ID = 3 − VGS = 3 − (−1.127017) = 4.127017 mA` (ตรวจ device: `0.5(2.872983)² = 4.127017` ✓); `VS = 4.127017 V`; `VD = 15 − 4.127017 = 10.872983 V`; `VDS = 10.872983 − 4.127017 = 6.745966 V`
5. **ตรวจ Saturation:** `VGS − VP = −1.127017 + 4 = 2.872983 V`; `6.745966 V ≥ 2.872983 V` ✓ → **MODEL_VALID**
6. **Load Line:** `VDS = 15 − ID(1+1) = 15 − 2ID`; ที่ ID = 4.127017 → V<sub>DS</sub> = 6.745966 V ✓ (จุดตัดแกน (0 V, 7.5 mA), (15 V, 0 mA))
7. **ข้อสังเกต:** V<sub>G</sub> = 3 V แต่ V<sub>GSQ</sub> = −1.127 V เพราะมี R<sub>S</sub> ยก Source ขึ้น 4.127 V — เป็นจุดที่ใบงานเน้นว่า V<sub>G</sub> ไม่เท่ากับ V<sub>GS</sub>

### 3.3 ตระกูล d-MOSFET — EE06 Voltage-Divider Bias (V<sub>GS</sub> เป็นบวกได้)

พารามิเตอร์: V<sub>DD</sub> = 15 V, R<sub>D</sub> = 0.5 kΩ, R<sub>S</sub> = 0.2 kΩ, R<sub>1</sub> = 400 kΩ, R<sub>2</sub> = 100 kΩ, I<sub>DSS</sub> = 8 mA, V<sub>P</sub> = −4 V

1. **Divider:** `VG = 15×100/500 = 3 V`
2. **Bias:** `VGS = 3 − 0.2·ID`; `k = 8/16 = 0.5 mA/V²`, `ID = 0.5(VGS + 4)²`
3. **แทนค่า:**
   ```text
   A = m·k = 0.2×0.5 = 0.1
   B = 1 − 2·m·k·VP = 1 − 2×0.1×(−4) = 1.8
   C = m·k·VP² − a = 0.1×16 − 3 = −1.4
   0.1VGS² + 1.8VGS − 1.4 = 0  ⇔  VGS² + 18VGS − 14 = 0
   VGS = −9 ± √95  →  0.746794 V (เลือก)  หรือ  −18.746794 V (ตัดทิ้ง)
   ```
4. **กระแสและโหนด:** `ID = (3 − 0.746794)/0.2 = 11.266028 mA` (ตรวจ device: `0.5(4.746794)² = 11.266028` ✓); `VS = 11.266028×0.2 = 2.253206 V`; `VD = 15 − 0.5×11.266028 = 9.366986 V`; `VDS = 7.113780 V`
5. **ตรวจ Saturation:** `VGS − VP = 0.746794 + 4 = 4.746794 V`; `7.113780 V ≥ 4.746794 V` ✓ → **MODEL_VALID**
6. **Load Line:** `VDS = 15 − ID(0.5+0.2) = 15 − 0.7ID`; ที่ ID = 11.266028 → 15 − 7.886220 = 7.113780 V ✓
7. **d-MOSFET กับ V<sub>GS</sub> > 0:** ตัวอย่าง EE04 (Fixed, V<sub>GG</sub> = +1 V): `ID = 0.5(1+4)² = 12.5 mA`, `VD = 15 − 0.5×12.5 = 8.75 V`, `VDS = 8.75 V ≥ 1 − (−4) = 5 V` → **MODEL_VALID** (ไม่ใช่ forward-bias error เพราะเป็น depletion MOSFET)
8. **EE05 (Self):** `VG = 0`, `VGS = −0.2ID`; แก้ได้ `VGS = −0.937742 V`, `ID = 4.688711 mA`, `VS = 0.937742 V`, `VD = 12.655644 V`, `VDS = 11.717902 V ≥ 3.062258 V` → **MODEL_VALID**

### 3.4 ตระกูล e-MOSFET — EE09 Drain-to-Gate Feedback (Source grounded)

พารามิเตอร์: V<sub>DD</sub> = 12 V, R<sub>D</sub> = 2 kΩ, R<sub>G</sub> = 1000 kΩ, V<sub>T</sub> = 2 V, K = 1 mA/V²

1. **Bias:** Gate ต่อ Drain ผ่าน R<sub>G</sub>, I<sub>G</sub> ≈ 0 → `VG ≈ VD`; Source ต่อกราวด์ → `VGS = VD = VDD − ID·RD = 12 − 2ID`
2. **Device:** `ID = K(VGS − VT)² = (VGS − 2)²` เมื่อ V<sub>GS</sub> > 2 V
3. **แทนค่า:**
   ```text
   A = m·k = 2×1 = 2
   B = 1 − 2·m·k·VT = 1 − 2×2×1×2 = −7
   C = m·k·VT² − a = 2×1×4 − 12 = −4
   2VGS² − 7VGS − 4 = 0
   VGS = (7 ± √(49 + 32))/4 = (7 ± 9)/4  →  4 V (เลือก)  หรือ  −0.5 V (ตัดทิ้ง < VT = 2 V)
   ```
4. **กระแสและโหนด:** `ID = (4 − 2)² = 4 mA`; `VS = 0 V`; `VD = 12 − 4×2 = 4 V`; `VG ≈ VD = 4 V`; `VDS = 4 V`
5. **ตรวจ Saturation:** `VGS − VT = 2 V`; `4 V ≥ 2 V` ✓ → **MODEL_VALID**
6. **Load Line:** `VDS = 12 − 2ID`; ที่ ID = 4 mA → V<sub>DS</sub> = 4 V ✓ (จุดตัดแกน (0 V, 6 mA), (12 V, 0 mA))

![EE09 feedback graphs](screenshots/ee09-feedback-graphs.jpg)

**EE08 (Divider):** V<sub>G</sub> = 15×100/300 = 5 V; `VGS = 5 − 0.5ID`; K = 0.5, V<sub>T</sub> = 2:
`A = 0.5×0.5 = 0.25`, `B = 1 − 2×0.25×2 = 0`, `C = 0.25×4 − 5 = −4` → `0.25VGS² − 4 = 0` → `VGS = ±4` → เลือก **V<sub>GS</sub> = 4 V** (ราก −4 V ตัดทิ้งเพราะ ≤ V<sub>T</sub>)
`ID = 0.5(4−2)² = 2 mA`; `VS = 2×0.5 = 1 V`; `VD = 15 − 2×2 = 11 V`; `VDS = 10 V ≥ 4 − 2 = 2 V` ✓

### 3.5 Fixed Bias (m = 0) — EE01, EE04, EE07

Bias Line เป็นเส้นตั้ง `VGS = a = VGG` จึงแทนค่าได้ตรง:

| กรณี | อุปกรณ์ | V<sub>GS</sub> = V<sub>GG</sub> | I<sub>D</sub> = k(V<sub>GS</sub> − V<sub>t</sub>)² | V<sub>D</sub> = V<sub>DD</sub> − I<sub>D</sub>R<sub>D</sub> | V<sub>DS</sub> | เงื่อนไข Saturation | ผล |
|---|---|---:|---:|---:|---:|---|---|
| EE01 | JFET | −2 V | 0.5(−2+4)² = 2 mA | 15 − 2×2 = 11 V | 11 V | ≥ −2+4 = 2 V ✓ | `MODEL_VALID` |
| EE04 | d-MOSFET | +1 V | 0.5(1+4)² = 12.5 mA | 15 − 0.5×12.5 = 8.75 V | 8.75 V | ≥ 1+4 = 5 V ✓ | `MODEL_VALID` |
| EE07 | e-MOSFET | +4 V | 1(4−2)² = 4 mA | 15 − 2×4 = 7 V | 7 V | ≥ 4−2 = 2 V ✓ | `MODEL_VALID` |

> EE01: V<sub>G</sub> = V<sub>GG</sub> = −2 V, V<sub>S</sub> = 0 V, V<sub>GS</sub> = V<sub>G</sub> − V<sub>S</sub> = −2 V ✓

### 3.6 Equation consistency — สรุปการตรวจสอบข้ามสมการ

| ตระกูล | สมการอุปกรณ์ | ตัวอย่าง | ตรวจ device residual | ตรวจ bias line | ตรวจ quadratic root ↔ bisection | ตรวจ KVL/โหนด | ตรวจ Saturation |
|---|---|---|---|---|---|---|---|
| JFET | Shockley `ID = IDSS(1 − VGS/VP)²` | EE01, EE02, EE03 + 2 random ต่อไบอัส | ✓ | ✓ | ✓ (m > 0: EE02, EE03) | ✓ | ✓ |
| d-MOSFET | Shockley (ใช้ได้ทั้ง V<sub>GS</sub> ลบ/ศูนย์/บวก) | EE04, EE05, EE06 | ✓ | ✓ | ✓ (EE05, EE06) | ✓ | ✓ |
| e-MOSFET | Square-law `ID = K(VGS − VT)²` | EE07, EE08, EE09 | ✓ | ✓ | ✓ (EE08, EE09) | ✓ | ✓ |

`tests/verify_math.py` ตรวจสมการเหล่านี้กับ **ทุกวงจร** ที่ทดสอบ (9 ref + 4 demo + 10 extra + 135 random = 158 วงจรที่แก้สมการได้; อีก 23 เป็น invalid inputs): residual ของ device law และ bias line ต้อง ≤ 1e-7·max(1, |I<sub>D</sub>|, |V<sub>GS</sub>|) และ KVL ต้องตรงภายใน 1e-12

---

## 4. ผลที่สังเกตได้จากแอปจริง (EE01–EE09)

ค่าที่แสดงใน UI ปัดเป็น 3 ตำแหน่ง; ตารางนี้แสดงค่าความละเอียด 6 ตำแหน่งจาก independent model (ซึ่งตรงกับ JS solver ใน `tests/js_results.json`)

| กรณี | ประเภท / ไบอัส | k (mA/V²) | a (V) | m (kΩ) | I<sub>DQ</sub> (mA) | V<sub>GSQ</sub> (V) | V<sub>DSQ</sub> (V) | V<sub>G</sub> (V) | V<sub>S</sub> (V) | V<sub>D</sub> (V) | V<sub>GS</sub>−V<sub>P/T</sub> (V) | Margin V<sub>DS</sub>−(V<sub>GS</sub>−V<sub>t</sub>) | สถานะ |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| EE01 | JFET / Fixed | 0.5 | −2 | 0 | 2.000000 | −2.000000 | 11.000000 | −2.000000 | 0.000000 | 11.000000 | 2.000000 | 9.000000 | `MODEL_VALID` |
| EE02 | JFET / Self | 0.5 | 0 | 1 | 2.000000 | −2.000000 | 9.000000 | 0.000000 | 2.000000 | 11.000000 | 2.000000 | 7.000000 | `MODEL_VALID` |
| EE03 | JFET / Divider | 0.5 | 3 | 1 | 4.127017 | −1.127017 | 6.745966 | 3.000000 | 4.127017 | 10.872983 | 2.872983 | 3.872983 | `MODEL_VALID` |
| EE04 | d-MOSFET / Fixed | 0.5 | 1 | 0 | 12.500000 | 1.000000 | 8.750000 | 1.000000 | 0.000000 | 8.750000 | 5.000000 | 3.750000 | `MODEL_VALID` |
| EE05 | d-MOSFET / Self | 0.5 | 0 | 0.2 | 4.688711 | −0.937742 | 11.717902 | 0.000000 | 0.937742 | 12.655644 | 3.062258 | 8.655644 | `MODEL_VALID` |
| EE06 | d-MOSFET / Divider | 0.5 | 3 | 0.2 | 11.266028 | 0.746794 | 7.113780 | 3.000000 | 2.253206 | 9.366986 | 4.746794 | 2.366986 | `MODEL_VALID` |
| EE07 | e-MOSFET / Fixed | 1 | 4 | 0 | 4.000000 | 4.000000 | 7.000000 | 4.000000 | 0.000000 | 7.000000 | 2.000000 | 5.000000 | `MODEL_VALID` |
| EE08 | e-MOSFET / Divider | 0.5 | 5 | 0.5 | 2.000000 | 4.000000 | 10.000000 | 5.000000 | 1.000000 | 11.000000 | 2.000000 | 8.000000 | `MODEL_VALID` |
| EE09 | e-MOSFET / Feedback | 1 | 12 | 2 | 4.000000 | 4.000000 | 4.000000 | 4.000000 | 0.000000 | 4.000000 | 2.000000 | 2.000000 | `MODEL_VALID` |

**ค่าที่ตรวจจาก UI จริง (ข้อความบนการ์ดผลลัพธ์):**
`EE01: 2 mA / −2 V / 11 V` · `EE02: 2 mA / −2 V / 9 V` · `EE03: 4.127 mA / −1.127 V / 6.746 V` · `EE04: 12.5 mA / 1 V / 8.75 V` · `EE05: 4.689 mA / −0.938 V / 11.718 V` · `EE06: 11.266 mA / 0.747 V / 7.114 V` · `EE07: 4 mA / 4 V / 7 V` · `EE08: 2 mA / 4 V / 10 V` · `EE09: 4 mA / 4 V / 4 V` — ตรงกับตารางอ้างอิงทุกค่า และป้ายสถานะเป็น `MODEL_VALID` ทั้ง 9 กรณี

**รากที่ถูกตัดทิ้ง (xRej):** EE02 −8 V, EE03 −8.872983 V, EE05 −17.062258 V, EE06 −18.746794 V, EE08 −4 V, EE09 −0.5 V — ทุกค่าอยู่ ≤ V<sub>t</sub> ของอุปกรณ์นั้น และไม่ถูกนำมาใช้เป็นคำตอบ (กรณี m = 0 ไม่มีสมการกำลังสอง)

---

## 5. Parameter Study (Sensitivity)

### 5.1 EE02 — เปลี่ยน R<sub>S</sub> (Self-Bias negative feedback)

พารามิเตอร์คงที่: V<sub>DD</sub> = 15 V, R<sub>D</sub> = 2 kΩ, R<sub>G</sub> = 1000 kΩ, I<sub>DSS</sub> = 8 mA, V<sub>P</sub> = −4 V

| R<sub>S</sub> (kΩ) | I<sub>DQ</sub> (mA) | V<sub>GSQ</sub> (V) | V<sub>S</sub> (V) | V<sub>D</sub> (V) | V<sub>DSQ</sub> (V) | V<sub>GS</sub>−V<sub>P</sub> (V) | สถานะ |
|---:|---:|---:|---:|---:|---:|---:|---|
| 0.5 | 3.0557 | −1.5279 | 1.5279 | 8.8885 | 7.3607 | 2.4721 | `MODEL_VALID` |
| **1.0** (EE02) | **2.0000** | **−2.0000** | 2.0000 | 11.0000 | 9.0000 | 2.0000 | `MODEL_VALID` |
| 1.5 | 1.5086 | −2.2630 | 2.2630 | 11.9827 | 9.7197 | 1.7370 | `MODEL_VALID` |
| 2.0 (DEMO-RS) | 1.2192 | −2.4384 | 2.4384 | 12.5616 | 10.1231 | 1.5616 | `MODEL_VALID` |
| 3.0 | 0.8889 | −2.6667 | 2.6667 | 13.2222 | 10.5556 | 1.3333 | `MODEL_VALID` |

**การตีความ:** R<sub>S</sub> ทำหน้าที่เป็น negative feedback — เมื่อ I<sub>D</sub> เพิ่มขึ้น แรงดันตกคร่อม R<sub>S</sub> (V<sub>S</sub> = I<sub>D</sub>R<sub>S</sub>) สูงขึ้น ทำให้ V<sub>GS</sub> = −I<sub>D</sub>R<sub>S</sub> เป็นลบมากขึ้น อุปกรณ์นำกระแสน้อยลงตาม Shockley → **I<sub>D</sub> ลดลง, V<sub>GS</sub> เป็นลบมากขึ้น, V<sub>S</sub> และ V<sub>D</sub> สูงขึ้น, V<sub>DS</sub> เพิ่มขึ้น** (Q เลื่อนลงตามเส้น Shockley ไปทางซ้าย) และกราฟ A เส้น Bias มีความชันลดลง (`ID = −VGS/RS`) ทำให้จุดตัดเลื่อนตาม

### 5.2 EE02 — เปลี่ยน V<sub>DD</sub> (ผลต่อ Region และ Model Validity)

| V<sub>DD</sub> (V) | I<sub>DQ</sub> (mA) | V<sub>GSQ</sub> (V) | V<sub>D</sub> (V) | V<sub>DSQ</sub> (V) | ต้องมี V<sub>DS</sub> ≥ (V) | สถานะ |
|---:|---:|---:|---:|---:|---:|---|
| 6 | 2.0000 | −2.0000 | 2.0000 | 0.0000 | 2.0000 | `NOT_VALID · REGION` |
| 7.5 | 2.0000 | −2.0000 | 3.5000 | 1.5000 | 2.0000 | `NOT_VALID · REGION` |
| **8.0** (ขอบเขต) | 2.0000 | −2.0000 | 4.0000 | 2.0000 | 2.0000 | `MODEL_VALID` (พอดีเกณฑ์) |
| 9.0 | 2.0000 | −2.0000 | 5.0000 | 3.0000 | 2.0000 | `MODEL_VALID` |
| 15.0 (EE02) | 2.0000 | −2.0000 | 11.0000 | 9.0000 | 2.0000 | `MODEL_VALID` |

**การตีความ:** ใน Self-Bias ค่า Q = (I<sub>D</sub>, V<sub>GS</sub>) = (2 mA, −2 V) **ไม่ขึ้นกับ V<sub>DD</sub>** เพราะสมการอุปกรณ์กับ Bias Line ไม่มี V<sub>DD</sub>; แต่ V<sub>DD</sub> ต้องสูงพอให้ V<sub>DS</sub> = V<sub>DD</sub> − I<sub>D</sub>(R<sub>D</sub>+R<sub>S</sub>) ≥ V<sub>GS</sub> − V<sub>P</sub> = 2 V → `VDD ≥ 2 + 2×3 = 8 V` เมื่อ V<sub>DD</sub> = 6 V สมการ Shockley ยังให้ตัวเลขเดิม แต่ **แบบจำลองใช้ไม่ได้** เพราะ V<sub>DS</sub> = 0 V < 2 V (อุปกรณ์เข้าสู่ย่าน Ohmic จริง) แอปจึงรายงาน `NOT_VALID · REGION` และไม่ประกาศ `MODEL_VALID`

### 5.3 EE07 — เปลี่ยน V<sub>GG</sub> (Cutoff → Conduction → Region ไม่ผ่าน)

พารามิเตอร์คงที่: V<sub>DD</sub> = 15 V, R<sub>D</sub> = 2 kΩ, R<sub>G</sub> = 1000 kΩ, V<sub>T</sub> = 2 V, K = 1 mA/V²

| V<sub>GG</sub> (V) | I<sub>DQ</sub> (mA) | V<sub>GSQ</sub> (V) | V<sub>DSQ</sub> (V) | V<sub>GS</sub>−V<sub>T</sub> (V) | สถานะ | เหตุผล |
|---:|---:|---:|---:|---:|---|---|
| 1.0 | 0 | 1.0000 | 15.0000 | −1.0000 | `CUTOFF` | V<sub>GS</sub> ≤ V<sub>T</sub> → ไม่มีช่องนำกระแส |
| 1.5 | 0 | 1.5000 | 15.0000 | −0.5000 | `CUTOFF` | V<sub>GS</sub> ≤ V<sub>T</sub> |
| 2.0 | 0 | 2.0000 | 15.0000 | 0.0000 | `CUTOFF` | ขอบเขตพอดี (V<sub>GS</sub> = V<sub>T</sub>) |
| 2.5 | 0.2500 | 2.5000 | 14.5000 | 0.5000 | `MODEL_VALID` | ID = 1(0.5)² = 0.25 mA; V<sub>DS</sub> 14.5 ≥ 0.5 ✓ |
| 4.0 (EE07) | 4.0000 | 4.0000 | 7.0000 | 2.0000 | `MODEL_VALID` | ID = 1(2)² = 4 mA; V<sub>DS</sub> 7 ≥ 2 ✓ |
| 6.0 | 16.0000 | 6.0000 | −17.0000 | 4.0000 | `NOT_VALID · REGION` | ID = 1(4)² = 16 mA → V<sub>D</sub> = 15 − 32 = −17 V < 4 V |

**การตีความ:** ที่ V<sub>GG</sub> = 1 V (< V<sub>T</sub> = 2 V) เกตไม่เปิดช่องนำกระแส → I<sub>D</sub> = 0, V<sub>D</sub> = V<sub>DD</sub> = 15 V, Q อยู่ที่ (V<sub>GS</sub> = 1 V, I<sub>D</sub> = 0) บนแกน V<sub>GS</sub>–I<sub>D</sub> (Cutoff เป็นสถานะที่แบบจำลองรองรับ ไม่ใช่ error) กราฟ B แสดง Q ที่ (15 V, 0 mA) ปลายล่างของเส้นโหลด ส่วนการเพิ่ม V<sub>GG</sub> มากเกินไป (6 V) ทำให้กระแสสูงจน R<sub>D</sub> รับแรงดันเกือบทั้งหมด → V<sub>DS</sub> ติดลบ ไม่ใช่ Saturation

### 5.4 EE03 — เปลี่ยน R<sub>2</sub> (จาก Divider ปกติ → Region ไม่ผ่าน → JFET Forward Bias)

พารามิเตอร์คงที่: V<sub>DD</sub> = 15 V, R<sub>D</sub> = 1 kΩ, R<sub>S</sub> = 1 kΩ, R<sub>1</sub> = 400 kΩ, I<sub>DSS</sub> = 8 mA, V<sub>P</sub> = −4 V

| R<sub>2</sub> (kΩ) | V<sub>G</sub> (V) | I<sub>DQ</sub> (mA) | V<sub>GSQ</sub> (V) | V<sub>DSQ</sub> (V) | V<sub>GS</sub>−V<sub>P</sub> (V) | สถานะ |
|---:|---:|---:|---:|---:|---:|---|
| 100 (EE03) | 3.0000 | 4.1270 | −1.1270 | 6.7460 | 2.8730 | `MODEL_VALID` |
| 300 | 6.4286 | 6.7534 | −0.3248 | 1.4932 | 3.6752 | `NOT_VALID · REGION` |
| 457.14 (ขอบเขต V<sub>GS</sub>=0) | 8.0000 | 8.0000 | 0.0000 | −1.0000 | 4.0000 | `NOT_VALID · REGION` (V<sub>GS</sub> = 0 ยังไม่เกิน 0 แต่ V<sub>DS</sub> ไม่ผ่าน) |
| 500 | 8.3333 | 8.2671 | +0.0662 | −1.5342 | 4.0662 | `NOT_VALID · FORWARD BIAS` |
| 800 (DEMO-FWD) | 10.0000 | 9.6148 | +0.3852 | −4.2297 | 4.3852 | `NOT_VALID · FORWARD BIAS` |

**การตีความ:** การเพิ่ม R<sub>2</sub> ทำให้ V<sub>G</sub> สูงขึ้น → V<sub>GS</sub> สูงขึ้น → I<sub>D</sub> สูงขึ้นและ V<sub>DS</sub> ลดลง เริ่มล้มเหลวที่เงื่อนไข Saturation ก่อน (`not_saturation` เมื่อ V<sub>DS</sub> < V<sub>GS</sub> − V<sub>P</sub>) เมื่อ V<sub>G</sub> สูงถึง 8 V (R<sub>2</sub> = 3200/7 ≈ 457.14 kΩ) จะได้ V<sub>GS</sub> = 0 พอดี (เพราะที่ V<sub>GS</sub> = 0, I<sub>D</sub> = I<sub>DSS</sub> = 8 mA และ V<sub>G</sub> = I<sub>D</sub>R<sub>S</sub> = 8 V) และเมื่อ R<sub>2</sub> มากกว่านี้ V<sub>GS</sub> > 0 → Gate–Channel ของ N-JFET ไบอัสตรง → `NOT_VALID · FORWARD BIAS` (ลำดับความสำคัญของ forward bias มากกว่า region)

### 5.5 EE08 — ขอบเขต Cutoff ของ e-MOSFET Divider

V<sub>G</sub> = 15·R<sub>2</sub>/(200 + R<sub>2</sub>); เงื่อนไข Cutoff คือ V<sub>G</sub> ≤ V<sub>T</sub> = 2 V → `15R2 = 2(200 + R2)` → **R<sub>2</sub> ≤ 400/13 ≈ 30.77 kΩ → Cutoff**

| R<sub>2</sub> (kΩ) | V<sub>G</sub> (V) | V<sub>GSQ</sub> (V) | I<sub>DQ</sub> (mA) | V<sub>DSQ</sub> (V) | สถานะ |
|---:|---:|---:|---:|---:|---|
| 20 | 1.3636 | 1.3636 | 0 | 15.0000 | `CUTOFF` |
| 33.33 | 2.1429 | 2.1381 | 0.0095 | 14.9762 | `MODEL_VALID` (นำกระแสน้อยมาก) |
| 100 (EE08) | 5.0000 | 4.0000 | 2.0000 | 10.0000 | `MODEL_VALID` |

---

## 6. หลักฐาน Model Limits: Cutoff, Region ไม่ผ่าน, Forward Bias, Input Invalid

### 6.1 สถานการณ์สาธิตในแอป (preset `DEMOS`)

| Demo | วงจร | I<sub>DQ</sub> (mA) | V<sub>GSQ</sub> (V) | V<sub>DSQ</sub> (V) | V<sub>G</sub> (V) | V<sub>S</sub> (V) | V<sub>D</sub> (V) | V<sub>DS</sub> ที่ต้องมี (V) | `accepted` | สถานะ |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| `DEMO-RS` | JFET Self, R<sub>S</sub>=2 kΩ | 1.219224 | −2.438447 | 10.123106 | 0 | 2.438447 | 12.561553 | 1.561553 | `true` | `MODEL_VALID` |
| `DEMO-CUT` | e-MOSFET Fixed, V<sub>GG</sub>=1 V | 0 | 1.000000 | 15.000000 | 1.000000 | 0 | 15.000000 | −1.000000 | `false` | `CUTOFF` |
| `DEMO-REG` | JFET Self, V<sub>DD</sub>=6 V | 2.000000 | −2.000000 | 0.000000 | 0 | 2.000000 | 2.000000 | 2.000000 | `false` | `not_saturation` (`NOT_VALID · REGION`) |
| `DEMO-FWD` | JFET Divider, R<sub>2</sub>=800 kΩ | 9.614835 | +0.385165 | −4.229670 | 10.000000 | 9.614835 | 5.385165 | 4.385165 | `false` | `NOT_VALID · FORWARD BIAS` |

**DEMO-RS (Sensitivity):** `VGS = −2ID`; `0.5VGS² + 9VGS + 16 = 0` → `VGS = (−9 ± √17)/2` → เลือก **−2.438447 V** (อีกราก −6.561553 V < V<sub>P</sub> ตัดทิ้ง); `ID = 1.219224 mA`; `VS = 2.438447 V`; `VD = 12.561553 V`; `VDS = 10.123106 V ≥ 1.561553 V` ✓ → `MODEL_VALID`

**DEMO-CUT (Cutoff):** `a = VGG = 1 V`, `VT = 2 V` → `a − VT = −1 V ≤ 0` → ไม่มีช่องนำกระแส: `ID = 0`, `VGS = 1 V`, `VD = VDD = 15 V`, `VS = 0`, `VDS = 15 V` — แอปแสดงป้าย `CUTOFF` (amber) และไม่อนุญาตให้ตีความเป็น `MODEL_VALID`; กราฟ A แสดงเส้น Bias ตั้งที่ V<sub>GS</sub> = 1 V ตัดแกน I<sub>D</sub> = 0 ที่ Q (1 V, 0 mA) และกราฟ B แสดง Q ที่ (15 V, 0 mA) บนเส้นโหลด

**DEMO-REG (Region ไม่ผ่าน):** สมการ Shockley กับ Bias Line ยังให้ `ID = 2 mA, VGS = −2 V`; `VS = 2 V`; `VD = 6 − 2×2 = 2 V`; `VDS = 0 V` แต่เกณฑ์ Saturation ต้องมี `VDS ≥ VGS − VP = 2 V` → **ไม่ผ่าน** แอปแสดงป้าย `NOT_VALID · REGION` (แดง) พร้อมข้อความ "ต้องมี VDS ≥ VGS − VP = 2 V แต่ได้ VDS = 0 V" และติดป้าย "ยังไม่รับรองผล" บนจุด Q (สีแดง) ทั้งสองกราฟ — ไม่ประกาศ `MODEL_VALID`

**DEMO-FWD (JFET Forward Bias):** `VG = 15×800/(400+800) = 10 V`; quadratic: `0.5VGS² + 5VGS − 2 = 0` → `VGS = −5 ± √29` → เลือก **+0.385165 V** (อีกราก −10.385165 V ตัดทิ้ง); `ID = 0.5(4.385165)² = 9.614835 mA`; `VS = 9.614835 V`; `VD = 15 − 9.614835 = 5.385165 V`; `VDS = −4.229670 V`
→ รากที่เลือกทำให้ V<sub>GS</sub> > 0 ซึ่งทำให้ Gate–Channel ของ N-JFET ไบอัสตรง อยู่นอกขอบเขต Shockley ของใบงาน → `NOT_VALID · FORWARD BIAS` (ตรวจพบก่อน Region แม้ V<sub>DS</sub> จะไม่ผ่าน Saturation เช่นกัน) แอปแสดงคำเตือน "VGS = 0.385 V > 0 V ทำให้ Gate–Channel ของ N-JFET ไบอัสตรง (Forward Bias)…" และวาดส่วนต่อ Shockley นอกขอบเขตเป็นเส้นประแดง + พื้นที่เฉด "VGS > 0 นอกขอบเขต JFET"; กราฟ B ขยายแกนซ้ายถึง V<sub>DS</sub> ≈ −5 V และวาดส่วนต่อเส้นโหลดเป็นเส้นประแดง "VDS < 0" เพื่อให้เห็นว่า Q อยู่นอกย่าน Saturation

| Cutoff — ผลลัพธ์ | Cutoff — กราฟ |
|---|---|
| ![Cutoff result](screenshots/cutoff-result.jpg) | ![Cutoff graphs](screenshots/cutoff-graphs.jpg) |

| Region ไม่ผ่าน — ผลลัพธ์ | Region ไม่ผ่าน — กราฟ |
|---|---|
| ![Region result](screenshots/region-result.jpg) | ![Region graphs](screenshots/region-graphs.jpg) |

| Forward Bias — ผลลัพธ์ | Forward Bias — กราฟ |
|---|---|
| ![Forward bias result](screenshots/forward-bias-result.jpg) | ![Forward bias graphs](screenshots/forward-bias-graphs.jpg) |

### 6.2 กรณีขอบเขตเพิ่มเติมที่ทดสอบ (ผ่านทั้ง JS และ Python)

| กรณี | วงจร | I<sub>DQ</sub> (mA) | V<sub>GSQ</sub> (V) | V<sub>DSQ</sub> (V) | สถานะ | คำอธิบาย |
|---|---|---:|---:|---:|---|---|
| JFET Fixed V<sub>GG</sub> = V<sub>P</sub> = −4 V | JFET/Fixed | 0 | −4.0000 | 15.0000 | `CUTOFF` | ขอบเขตพอดี a − V<sub>P</sub> = 0 |
| JFET Fixed V<sub>GG</sub> = −5 V | JFET/Fixed | 0 | −5.0000 | 15.0000 | `CUTOFF` | ต่ำกว่า V<sub>P</sub> |
| d-MOSFET Fixed V<sub>GG</sub> = −4.5 V | d-MOS/Fixed | 0 | −4.5000 | 15.0000 | `CUTOFF` | ต่ำกว่า V<sub>P</sub> |
| e-MOSFET Divider R<sub>2</sub> = 20 kΩ | e-MOS/Divider | 0 | 1.3636 | 15.0000 | `CUTOFF` | V<sub>G</sub> = 1.364 V < V<sub>T</sub> = 2 V |
| e-MOSFET Feedback V<sub>DD</sub> = V<sub>T</sub> = 2 V | e-MOS/Feedback | 0 | 2.0000 | 2.0000 | `CUTOFF` | a − V<sub>T</sub> = 0 → V<sub>D</sub> = V<sub>G</sub> = 2 V |
| e-MOSFET Fixed V<sub>GG</sub> = 1.5 V | e-MOS/Fixed | 0 | 1.5000 | 15.0000 | `CUTOFF` | V<sub>GS</sub> < V<sub>T</sub> |
| e-MOSFET Fixed V<sub>GG</sub> = 4 V, R<sub>D</sub> = 4 kΩ | e-MOS/Fixed | 4.0000 | 4.0000 | −1.0000 | `NOT_VALID · REGION` | V<sub>D</sub> = 15 − 16 = −1 V < 2 V |
| JFET Fixed V<sub>GG</sub> = +1 V | JFET/Fixed | 12.5000 | 1.0000 | −10.0000 | `NOT_VALID · FORWARD BIAS` | V<sub>GS</sub> > 0 (ตรวจ forward bias ก่อน region) |
| d-MOSFET Fixed V<sub>GG</sub> = +2 V, R<sub>D</sub> = 0.1 kΩ | d-MOS/Fixed | 18.0000 | 2.0000 | 13.2000 | `MODEL_VALID` | d-MOSFET ทำงานที่ V<sub>GS</sub> > 0 ได้; V<sub>DS</sub> 13.2 ≥ 6 ✓ |
| JFET Self R<sub>S</sub> = 1 MΩ | JFET/Self | 0.003912 | −3.911552 | 11.080625 | `MODEL_VALID` | V<sub>GS</sub> → V<sub>P</sub> แต่ไม่ถึง Cutoff; V<sub>DS</sub> 11.08 ≥ 0.0884 ✓ |

> กรณี `JFET Self R_S = 1 MΩ` แสดงให้เห็นว่า Self-Bias ไม่มีวันถึง Cutoff พอดีสำหรับ V<sub>P</sub> < 0 (I<sub>D</sub> ลดลงเชิงเดียวกับ 1/R<sub>S</sub>) — เป็นเหตุผลว่าทำไม Cutoff ของ JFET ต้องมาจาก Fixed Bias หรือ Divider (แต่ Divider ที่ V<sub>G</sub> เป็นบวกจะชน forward bias ก่อน) ในขอบเขตใบงาน

### 6.3 Input Invalid — 23 กรณี

ทดสอบแล้วทั้งใน JS solver และ Python model: ทุกกรณีได้ `status = 'input_invalid'`, `accepted = false` และ `errorKey` ตรงกับช่องที่ผิด:

| กลุ่ม | ตัวอย่างที่ทดสอบ | `errorKey` |
|---|---|---|
| ค่าว่าง / ไม่ใช่ตัวเลข | R<sub>S</sub> = `null`/ช่องว่าง, R<sub>2</sub> = `null` | `RS`, `R2` |
| ค่าแหล่งจ่าย/ตัวต้านทาน ≤ 0 | V<sub>DD</sub> = 0, −5; R<sub>D</sub> = 0, −2; R<sub>S</sub> = 0, −1; R<sub>G</sub> = 0; R<sub>1</sub> = 0; R<sub>2</sub> = −10 | `VDD`, `RD`, `RS`, `RG`, `R1`, `R2` |
| พารามิเตอร์อุปกรณ์ผิดช่วง | I<sub>DSS</sub> = 0, −8; V<sub>P</sub> = 0, +2 (JFET/d-MOS); V<sub>T</sub> = 0, −2; K = 0, −0.5 | `IDSS`, `VP`, `VT`, `K` |
| คู่ device/bias นอกขอบเขต | e-MOSFET + Self, JFET + Feedback, type = `unknown` | `null` (ข้อความ "ไม่รู้จักชนิด FET หรือรูปแบบไบอัสนี้ในขอบเขต Lab 06") |

**พฤติกรรมใน UI ที่ตรวจแล้ว:** เมื่อลบช่อง R<sub>D</sub> ของ EE02 → ป้ายเป็น `INPUT_INVALID`, ช่อง R<sub>D</sub> ได้คลาส `invalid` (กรอบแดง), การ์ดผลเป็น "—", กราฟทั้งสองแสดงข้อความ "ยังไม่แสดงกราฟ" และแผงสมการแสดงข้อความแจ้งแทน (ไม่ค้างกราฟ/คำตอบเดิม); เมื่อใส่ V<sub>P</sub> = 4 V → ช่อง V<sub>P</sub> ถูกไฮไลต์และข้อความ "VP = VGS(off) ต้องติดลบสำหรับ N-channel FET (ได้ 4 V)"; เมื่อใส่ค่ากลับคืน → กลับเป็น `MODEL_VALID` ทันที

---

## 7. Graphical Q-point Consistency

- **แหล่งข้อมูลเดียว:** ทั้งกราฟ A และ B รับออบเจกต์ผลลัพธ์ `r` จาก `solveCircuit` ตัวเดียวกัน (ไม่มีการคำนวณจุด Q แยกในฟังก์ชันวาดกราฟ) — พิกัด Q คือ `(r.VGS, r.ID)` ในกราฟ A และ `(r.VDS, r.ID)` ในกราฟ B
- **ตรวจสอบกับสมการ:**
  - กราฟ A: Q อยู่บน Shockley/Square-law (ตรวจ device residual) และบน Bias Line (ตรวจ bias residual) — ตัวอย่าง EE02: Q (−2 V, 2 mA) อยู่บน `ID = 0.5(VGS+4)²` และบน `ID = −VGS/1`
  - กราฟ B: Q อยู่บน `VDS = VDD − ID(RD+RS)` — ตัวอย่าง EE02: `15 − 3×2 = 9 V` ตรงกับ V<sub>DSQ</sub>; ตัวอย่าง EE09: `12 − 2×4 = 4 V`
  - กราฟ A ใช้แกน V<sub>GS</sub>–I<sub>D</sub>; กราฟ B ใช้แกน V<sub>DS</sub>–I<sub>D</sub> — ไม่มีการนำ Shockley ไปตัดกับ Drain Load Line บนแกนเดียวกัน (ตาม ER-04)
- **ตรวจอัตโนมัติในเบราว์เซอร์:** ทุก preset (13 รายการ) กราฟ A และ B มี Q marker (`circle`) อย่างละ 1 จุด; ไม่มีข้อความ `NaN`/`undefined` ในกราฟ/สมการ/ผลลัพธ์
- **กรณีไม่อยู่ใน Saturation:** Q ยังถูกวาด ณ ตำแหน่งที่คำนวณได้ แต่เป็นสีแดง + ป้าย "ยังไม่รับรองผล" และคำบรรยายระบุเหตุผล (เช่น V<sub>DS</sub> ไม่ถึงเกณฑ์) — ภาพ `region-graphs.jpg`, `forward-bias-graphs.jpg`
- **กรณี Cutoff:** Q อยู่ที่ (a, 0) บนกราฟ A และ (V<sub>D</sub>, 0) บนกราฟ B สี amber พร้อมป้าย "Cutoff: ID = 0" — ภาพ `cutoff-graphs.jpg`
- **กรณี V<sub>DS</sub> < 0:** กราฟ B ขยายขอบเขตซ้ายและวาดส่วนต่อเส้นโหลดเป็นเส้นประสีแดงในพื้นที่เฉด "VDS < 0" พร้อม Q สีแดงและคำบรรยายว่าอยู่นอกย่าน Saturation — ภาพ `forward-bias-graphs.jpg`
- **Schematic:** ตรวจด้วยภาพหน้าจอจริงทั้ง JFET (EE02 Self), d-MOSFET (EE04/EE05/EE06), e-MOSFET (EE07/EE08/EE09): สัญลักษณ์ JFET เป็นเส้นช่องทึบต่อเนื่อง + ลูกศรเกต, d-MOSFET ช่องต่อเนื่องแบบ MOSFET, e-MOSFET ช่องขาด 3 ขีด; ตำแหน่ง R<sub>G</sub>, R<sub>D</sub>, R<sub>S</sub>, R<sub>1</sub>, R<sub>2</sub>, V<sub>GG</sub> ตรงกับสมการที่ใช้ (เช่น Feedback ต่อ R<sub>G</sub> จาก Drain กลับ Gate; Divider ต่อ R<sub>1</sub> จาก V<sub>DD</sub> และ R<sub>2</sub> ลงกราวด์)

---

## 8. JS ↔ Python Cross-check (`tests/js_results.json`)

- **สิ่งที่บันทึก:** ผลของ `solveCircuit` จากหน้า `index.html` จริงใน Chromium วันที่ 2026-12-22 จำนวน **181 วงจร**
  - 9 กรณี EE01–EE09 (อ่านจาก `REF_CASES` ใน `index.html` โดยตรง)
  - 4 สถานการณ์สาธิต (อ่านจาก `DEMOS`)
  - 10 กรณีขอบเขตเพิ่มเติม
  - 23 อินพุตไม่ถูกต้อง
  - 135 วงจรสุ่ม (seed 20261222; 15 วงจรต่อคู่ device/bias × 9 คู่)
- **สิ่งที่เทียบ:** `status`, `accepted`, `errorKey`, `ID`, `VGS`, `VDS`, `VG`, `VS`, `VD`, `regionMin`, `k`, `a`, `m` (tolerance relative 1e-7, absolute 1e-9)
- **ผล:** `compared 181 circuits — JS (index.html solveCircuit, captured 2026-12-22) vs Python: all match`
- **วิธีสร้างใหม่:**
  1. `python tests/verify_math.py --write-cases cases.json` → ได้ไฟล์อินพุตของทั้ง 181 วงจร
  2. เสิร์ฟโฟลเดอร์ repo ผ่าน HTTP server และวาง `cases.json` ให้ fetch ได้
  3. เปิด `index.html` ในเบราว์เซอร์ แล้วรันโค้ดนี้ใน console:

     ```js
     const cases = await (await fetch('cases.json')).json();
     const num = v => (typeof v === 'number' && Number.isFinite(v)) ? v : null;
     const results = cases.map(c => {
       const r = solveCircuit(c.type, c.bias, c.params);
       return { type: c.type, bias: c.bias, params: c.params,
                status: r.status, accepted: !!r.accepted, errorKey: r.errorKey || null,
                ID: num(r.ID), VGS: num(r.VGS), VDS: num(r.VDS), VG: num(r.VG),
                VS: num(r.VS), VD: num(r.VD), regionMin: num(r.regionMin),
                k: num(r.k), a: num(r.a), m: num(r.m) };
     });
     // บันทึก { source, generated, count: results.length, results } เป็น tests/js_results.json
     ```
  4. `python tests/verify_math.py` → ส่วน [5] ตรวจ JS ↔ Python

**ตัวอย่างผลรัน `python tests/verify_math.py` (2026-12-22):**

```text
[1] Reference cases EE01–EE09 ......... ผ่าน 9/9 (ID, VGS, VDS, VG, VS, VD + physics identities)
[2] Demo scenarios + extra cases ...... ผ่าน 4 + 10 กรณี
[3] Input validation contract ......... 23/23 ผ่าน
[4] Randomised property tests ......... 135 วงจร: cutoff=13, forward_bias=11, not_saturation=43, valid=68
[5] Cross-check against browser-captured JS solver output
    compared 181 circuits — JS (index.html solveCircuit, captured 2026-12-22) vs Python: all match

ALL PASSED — 2829 checks
```

---

## 9. ข้อจำกัดของแบบจำลอง (Model Limits)

1. **DC อุดมคติ:** I<sub>G</sub> = 0 ทุกกรณี (ดังนั้น R<sub>G</sub> ไม่มีผลต่อ Q-point), ไม่มีความต้านทานภายในแหล่งจ่าย, ไม่มีกระแสรั่วของ diode/เกต, ไม่มี breakdown
2. **Saturation-only model:** Shockley และ Square-law ที่ใช้ในแลปนี้อยู่ในสมมติฐาน Saturation; โปรแกรม **ไม่แก้สมการย่าน Ohmic/Triode** — ถ้าค่าที่แก้ได้ไม่ผ่าน `VDS ≥ VGS − Vt` จะรายงาน `NOT_VALID · REGION` และติดป้าย "ยังไม่รับรองผล" เสมอ
3. **JFET:** ใช้ได้เฉพาะ `VP ≤ VGS ≤ 0`; ถ้าได้ V<sub>GS</sub> > 0 จะเป็น `NOT_VALID · FORWARD BIAS` (ไม่ใช้ Shockley ต่อในย่าน forward)
4. **d-MOSFET:** ใช้ Shockley เดียวกับ JFET แต่ยอมให้ V<sub>GS</sub> เป็นบวกได้ (V<sub>GS</sub> > V<sub>P</sub>) — ไม่ถือเป็น forward bias
5. **e-MOSFET:** ใช้ Square-law `ID = K(VGS − VT)²`; V<sub>GS</sub> ≤ V<sub>T</sub> เป็น Cutoff; ไม่รองรับ Self-Bias ในชุด EE01–EE09
6. **Feedback Bias:** ในใบงานใช้กับ e-MOSFET และ Source ต่อกราวด์; แบบจำลองสมมติ V<sub>G</sub> ≈ V<sub>D</sub> เพราะ I<sub>G</sub> ≈ 0
7. **ไม่รวม:** อุณหภูมิ, channel-length modulation (Early effect), ความจุ/ความถี่, สัญญาณ AC, การสวิงเอาต์พุต, กำลังไฟ, การเลือกค่าองค์ประกอบจริง
8. **Tolerance:** 1e-9 V สำหรับ Saturation, 1e-12 V สำหรับ Cutoff boundary, 1e-12 สำหรับ KVL; การแสดงผลปัด 3 ตำแหน่ง (ตัวเลขในตาราง §4 แสดง 6 ตำแหน่งเพื่อการตรวจสอบ)
9. **`NO_VALID_ROOT`:** เป็น defensive guard; ตามพีชคณิตเมื่อ a > V<sub>t</sub> จะได้ D = 1 + 4mk(a−V<sub>t</sub>) > 0 และรากมากกว่า V<sub>t</sub> เสมอ จึงไม่สามารถเกิดขึ้นได้จากอินพุตที่ผ่าน validation

---

## 10. สรุปหลักฐานตามเกณฑ์ให้คะแนน

| เกณฑ์ | หลักฐาน |
|---|---|
| **Coverage (2)** — 3 ชนิด FET, 4 bias methods, EE01–EE09 | ตาราง §3 (ที่มาของค่าพารามิเตอร์), §4 (ผลครบ 9 กรณี), `REF_CASES`/`ALLOWED_BIAS` ใน `index.html`, ภาพ `app-overview.jpg`, `ee02-graphs.jpg`, `ee09-feedback-graphs.jpg` |
| **Q-point Equations & Units (3)** — แก้สมการถูก เลือกรากฟิสิกส์ โหนดถูกต้อง | §3.1–§3.6 (งานคำนวณมือครบ JFET, d-MOSFET, e-MOSFET; รากที่ตัดทิ้ง; KVL/โหนด), `ee02-equations.jpg`, `tests/verify_math.py` (2829 checks, 181 วงจร JS ↔ Python ตรงกัน) |
| **Graphical Q-point (2)** — Transfer × Bias และ Q บน Drain Load Line | §7, ภาพ `ee02-graphs.jpg`, `ee09-feedback-graphs.jpg`, `cutoff-graphs.jpg`, `region-graphs.jpg`, `forward-bias-graphs.jpg`; ตรวจอัตโนมัติว่าทุก preset มี Q marker ครบทั้งสองกราฟ |
| **Parameter Study & Model Validity (2)** — ปรับค่าแล้วผลถูกต้อง อธิบาย Cutoff/Warning | §5 (RS, VDD, VGG, R2 sweeps + ขอบเขตวิกฤต VDD=8 V, VGG=2 V, R2=30.77/457.14 kΩ), §6 (Cutoff, Region ไม่ผ่าน, Forward bias, d-MOSFET VGS>0, Input Invalid 23 กรณี; `accepted=false` ทุกกรณีที่ไม่ผ่าน) |
| **Demo & Explanation (1)** | README (วิธีรัน, ตารางผล, สถานการณ์สาธิต, กติกาสถานะ, ข้อจำกัด), `docs/design.md` (mapping ER-01–ER-06), เอกสารนี้, แอปที่แสดงสมการและเหตุผลประกอบทุกขั้น |
