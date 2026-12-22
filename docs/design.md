# Lab 06 — Design & Requirements Mapping

เอกสารนี้อธิบายว่าโจทย์ของใบงาน Lab 06 (รวมถึง ER-01 ถึง ER-06) ถูกแปลงเป็นการออกแบบและโค้ดอย่างไร และสรุป "สัญญา" (contract) ของ solver, สถานะการทำงาน, พารามิเตอร์ และกราฟ เพื่อให้ตรวจสอบย้อนกลับได้

## 1. เป้าหมายของระบบ

วิเคราะห์จุดทำงาน DC ของ FET ชนิด N-channel 3 ตระกูล (JFET, d-MOSFET, e-MOSFET) กับวงจรไบอัส 4 แบบ (Fixed, Self, Voltage-Divider, Drain-to-Gate Feedback) ตาม EE01–EE09 โดยผู้ใช้เลือกวงจร แก้ค่า พารามิเตอร์ แล้วเห็น Q-point, แรงดันโหนด, สถานะการทำงาน, กราฟ และสมการที่สอดคล้องกับอินพุตปัจจุบันทันที

## 2. Requirements → Implementation

| ข้อกำหนด | การออกแบบ/การทำให้เกิดขึ้น | หลักฐาน |
|---|---|---|
| **ER-01** ผลต้องสัมพันธ์กับอินพุตปัจจุบันจริง | ทุกช่องอินพุตผูก event `input` → `readInputs()` → `solveCircuit()` → วาดผล/กราฟ/สมการใหม่ทั้งหมดในฟังก์ชัน `update()` เดียว ไม่มีค่าที่คำนวณล่วงหน้าเก็บไว้ | ทดสอบในเบราว์เซอร์: EE02 เปลี่ยน R<sub>S</sub> 1→2 ได้ 1.219 mA / −2.438 V; เปลี่ยน V<sub>DD</sub> 6 V ได้สถานะ Region ไม่ผ่าน; `tests/verify_math.py` ตรวจว่า `REF_CASES`/`DEMOS` ใน `index.html` ตรงกับข้อมูลวงจรจริง |
| **ER-02** ห้ามยืนยัน Q-point ถ้าแบบจำลองไม่ครอบคลุม ต้องบอกเหตุผล (Cutoff, Input Invalid, Region ไม่ผ่าน, ไม่มี physical root) และไม่โชว์คำตอบเดิม | ตัวแปร `status` ถูกกำหนดในลำดับตายตัว (ดู §6): `input_invalid` → `cutoff` → `forward_bias` → `not_saturation` → `no_root` → `valid` เท่านั้นที่ `accepted = true` และขึ้นป้าย `MODEL_VALID`; กรณีอื่นแสดงป้ายแดง/amber และข้อความ 이유; เมื่ออินพุตผิดจะล้างกราฟ/สมการเป็นข้อความแจ้งเตือน (ไม่คงกราฟเดิม) | `tests/verify_math.py` ส่วน [2]–[4] (Cutoff 6 แบบ, Region ไม่ผ่าน, Forward bias, 23 invalid inputs, random 135 วงจร) + ภาพ `docs/screenshots/{cutoff,region,forward-bias}-*` |
| **ER-03** ทุกค่ามีหน่วย ชัดนิยามแรงดัน และตัวเลข/กราฟ/สถานะมาจากอินพุตชุดเดียวกัน | หน่วยกำกับทุกช่องอินพุตและผลลัพธ์ (V, mA, kΩ, mA/V²); แรงดันอ้างอิงกราวด์: V<sub>G</sub>, V<sub>S</sub>, V<sub>D</sub> เทียบกราวด์, V<sub>GS</sub> = V<sub>G</sub> − V<sub>S</sub>, V<sub>DS</sub> = V<sub>D</sub> − V<sub>S</sub>; ผลลัพธ์ `r` ชุดเดียวถูกส่งเข้า `renderResult`, `renderGraphs`, `renderEquations`; ใช้ mA·kΩ = V | KVL/หน่วยตรวจใน `tests/verify_math.py` (`check_physics`), ป้ายหน่วยใน UI และสมการ |
| **ER-04** Q บนกราฟมาจากผลคำนวณจริง สอดคล้องกับสมการทั้งสอง และแสดงข้อจำกัดเมื่อ Region ไม่รองรับ; Drain Load Line ใช้ตรวจ V<sub>DS</sub>–I<sub>D</sub> | กราฟ A (V<sub>GS</sub>–I<sub>D</sub>) วาด Transfer Curve + Bias Line ในระบบพิกัดเดียวกัน และวาง Q ที่ `(r.VGS, r.ID)`; กราฟ B (V<sub>DS</sub>–I<sub>D</sub>) วาด `V_DS = V_DD − I_D(R_D+R_S)` และวาง Q ที่ `(r.VDS, r.ID)`; รูปแบบ/สีของ Q เปลี่ยนตามสถานะ + คำบรรยายข้อจำกัด; เมื่อ V<sub>DS</sub> < 0 กราฟ B ขยายแกนซ้ายและวาดส่วนต่อเส้นโหลดเป็นเส้นประแดงพร้อมเฉด "VDS < 0" | `docs/screenshots/ee02-graphs.jpg`, `ee09-feedback-graphs.jpg`, `forward-bias-graphs.jpg`; ตรวจในเบราว์เซอร์ว่าทุก preset มี Q marker 1 จุดในแต่ละกราฟ |
| **ER-05** UI ต้องช่วยให้เลือกวงจร ปรับค่า เห็น Q และอธิบายผลได้ (อิสระด้าน UI) | หน้าเดียว: แผงตั้งค่า (preset + ชนิด FET + ไบอัส + อินพุต), Schematic SVG ตามชนิดอุปกรณ์/ไบอัส, แผงผล Q-point + สถานะ, กราฟ A/B, สมการ 4 ขั้น, การ์ดหลักการ และรายละเอียดขอบเขตแบบจำลอง; เป็นภาษาไทย อ่านง่าย รองรับจอแคบและพิมพ์ | `docs/screenshots/app-overview.jpg`, การทดสอบ DOM ในเบราว์เซอร์ (ทุก preset ไม่มี `NaN`/`undefined` และไม่มี console error) |
| **ER-06** ต้องอธิบายเหตุผลทางอิเล็กทรอนิกส์จากผล ไม่ใช่แค่ "โปรแกรมบอก PASS" | แผงสมการแสดงการแทนค่าจริงเป็นขั้นตอน: สมการอุปกรณ์ → สมการไบอัส → สมการกำลังสอง/การเลือกราก/ตัดรากที่ผิด → แรงดันโหนด → ตรวจ Saturation พร้อมเหตุผล; การ์ด "หลักการที่ควรสังเกต" อธิบายความหมายของจุดตัดและเงื่อนไขแบบจำลอง; เอกสาร `docs/validation.md` แสดงการคำนวณมือ | `docs/screenshots/ee02-equations.jpg`, `docs/validation.md` §2–§5 |

## 3. ความครอบคลุม EE01–EE09

| กรณี | อุปกรณ์ | ไบอัส | พารามิเตอร์ (V, kΩ, mA, mA/V²) | หมายเหตุการเลือกค่า |
|---|---|---|---|---|
| EE01 | JFET | Fixed | V<sub>DD</sub>=15, V<sub>GG</sub>=−2, R<sub>D</sub>=2, R<sub>G</sub>=1000, I<sub>DSS</sub>=8, V<sub>P</sub>=−4 | เลือก V<sub>GG</sub> = V<sub>P</sub>/2 = −2 V ให้ V<sub>GS</sub> อยู่กึ่งกลางช่วง 0…V<sub>P</sub> (ใช้ชุดอุปกรณ์เดียวกับ EE02/EE03) |
| EE02 | JFET | Self | V<sub>DD</sub>=15, R<sub>D</sub>=2, R<sub>S</sub>=1, R<sub>G</sub>=1000, I<sub>DSS</sub>=8, V<sub>P</sub>=−4 | ตามใบงาน |
| EE03 | JFET | Divider | V<sub>DD</sub>=15, R<sub>D</sub>=1, R<sub>S</sub>=1, R<sub>1</sub>=400, R<sub>2</sub>=100, I<sub>DSS</sub>=8, V<sub>P</sub>=−4 | ตามใบงาน; V<sub>G</sub> = 3 V ≠ V<sub>GS</sub> |
| EE04 | d-MOSFET | Fixed | V<sub>DD</sub>=15, V<sub>GG</sub>=+1, R<sub>D</sub>=0.5, R<sub>G</sub>=1000, I<sub>DSS</sub>=8, V<sub>P</sub>=−4 | ตามใบงาน; ทดสอบ V<sub>GS</sub> > 0 ของ depletion MOSFET |
| EE05 | d-MOSFET | Self | V<sub>DD</sub>=15, R<sub>D</sub>=0.5, R<sub>S</sub>=0.2, R<sub>G</sub>=1000, I<sub>DSS</sub>=8, V<sub>P</sub>=−4 | ใช้ชุด R<sub>D</sub>/R<sub>S</sub> เดียวกับ EE04/EE06 ตามที่ใบงานแนะนำ |
| EE06 | d-MOSFET | Divider | V<sub>DD</sub>=15, R<sub>D</sub>=0.5, R<sub>S</sub>=0.2, R<sub>1</sub>=400, R<sub>2</sub>=100, I<sub>DSS</sub>=8, V<sub>P</sub>=−4 | ตามใบงาน |
| EE07 | e-MOSFET | Fixed | V<sub>DD</sub>=15, V<sub>GG</sub>=4, R<sub>D</sub>=2, R<sub>G</sub>=1000, V<sub>T</sub>=2, K=1 | ตามใบงาน; V<sub>GG</sub> > V<sub>T</sub> |
| EE08 | e-MOSFET | Divider | V<sub>DD</sub>=15, R<sub>D</sub>=2, R<sub>S</sub>=0.5, R<sub>1</sub>=200, R<sub>2</sub>=100, V<sub>T</sub>=2, K=0.5 | ตามใบงาน; V<sub>G</sub> = 5 V > V<sub>T</sub> |
| EE09 | e-MOSFET | Feedback | V<sub>DD</sub>=12, R<sub>D</sub>=2, R<sub>G</sub>=1000, V<sub>T</sub>=2, K=1 | ตามใบงาน; Gate ต่อ Drain ผ่าน R<sub>G</sub>, V<sub>G</sub> ≈ V<sub>D</sub> |

**Bias method × Device ที่รองรับ** (`ALLOWED_BIAS`):

| อุปกรณ์ | Fixed | Self | Divider | Feedback |
|---|:---:|:---:|:---:|:---:|
| JFET | EE01 | EE02 | EE03 | — (ไม่อยู่ในขอบเขตใบงาน) |
| d-MOSFET | EE04 | EE05 | EE06 | — |
| e-MOSFET | EE07 | — (e-MOSFET enhancement ไม่มีช่องที่ V<sub>GS</sub> = 0 จึงไม่ใช้ Self-Bias) | EE08 | EE09 |

## 4. สถาปัตยกรรม

```text
index.html
├── <style>                      CSS (responsive, print)
├── <body>                       Hero · Control · Schematic · Result · Graphs · Equations · Learning · Footer
├── <script id="fet-core">       ค่าคงที่ + ข้อมูล EE01–EE09/DEMOS + solveCircuit()  ← ไม่แตะ DOM (ทดสอบได้)
└── <script id="fet-ui">         $ · preset/state · renderInputs/Result/Schematic/Graphs/Equations · event wiring
```

- **ไม่มี dependency ภายนอก** — เปิดไฟล์เดียวได้ทันที; กราฟเป็น inline SVG ที่สร้างจาก JavaScript (`drawTransferGraph`, `drawLoadGraph`, `drawChart`) ไม่ใช้ไลบรารีchart
- **แยก core ออกจาก UI** — `solveCircuit(type, bias, raw)` เป็นฟังก์ชันบริสุทธิ์ (pure) คืนออบเจกต์ผลลัพธ์เดียว; ทดสอบผ่าน browser console/evaluate หรือหน้าเว็บ
- **ข้อมูลชุดเดียว** — `PARAM_KEYS` กำหนดช่องอินพุตที่ต้องมีของแต่ละคู่ device/bias; `PARAM_META` เก็บ symbol/หน่วย/คำอธิบาย; `REF_CASES` และ `DEMOS` เป็นแหล่งข้อมูล preset

### ผลลัพธ์ของ `solveCircuit` (contract)

| ฟิลด์ | ความหมาย |
|---|---|
| `ok` | `true` ถ้าอินพุตผ่าน validation และแก้สมการได้ (รวม Cutoff/ไม่ผ่าน Region) |
| `accepted` | `true` เฉพาะสถานะ `valid` (MODEL_VALID) |
| `status` | `'valid' \| 'cutoff' \| 'forward_bias' \| 'not_saturation' \| 'no_root' \| 'input_invalid'` |
| `errorKey`, `error` | เฉพาะอินพุตผิด: ชื่อพารามิเตอร์ที่ผิด (ใช้ไฮไลต์ช่อง) และข้อความภาษาไทย |
| `message` | คำอธิบายสถานะสำหรับแสดงผล |
| `p`, `keys`, `hasRS`, `RS` | ค่าอินพุตที่ normalize แล้ว และรายการพารามิเตอร์ของวงจร |
| `vt`, `vtName`, `k`, `over` | V<sub>t</sub> (V<sub>P</sub> หรือ V<sub>T</sub>), ชื่อ, ค่า k (mA/V²), `a − Vt` |
| `a`, `m`, `VGdiv` | สัมประสิทธิ์ของ Bias Line `VGS = a − m·ID` และ V<sub>G</sub> ของ divider |
| `cutoff`, `quad` | ธง Cutoff และ `{A,B,C,D,xPhys,xRej}` ของสมการกำลังสอง (ถ้ามี) |
| `ID`, `VGS`, `VDS`, `VG`, `VS`, `VD`, `regionMin` | ผลลัพธ์หลักและโหนด; `regionMin = VGS − Vt` |

## 5. คณิตศาสตร์ของ solver

### 5.1 สมการอุปกรณ์

| อุปกรณ์ | สมการ | k | V<sub>t</sub> | นำกระแสเมื่อ |
|---|---|---|---|---|
| JFET, d-MOSFET | I<sub>D</sub> = I<sub>DSS</sub>(1 − V<sub>GS</sub>/V<sub>P</sub>)² ≡ k(V<sub>GS</sub> − V<sub>P</sub>)² | I<sub>DSS</sub>/V<sub>P</sub>² | V<sub>P</sub> < 0 | V<sub>GS</sub> > V<sub>P</sub> |
| e-MOSFET | I<sub>D</sub> = K(V<sub>GS</sub> − V<sub>T</sub>)² | K | V<sub>T</sub> > 0 | V<sub>GS</sub> > V<sub>T</sub> |

### 5.2 Bias Line รวม `VGS = a − m·ID`

| วิธีไบอัส | a | m | V<sub>G</sub> |
|---|---|---|---|
| Fixed | V<sub>GG</sub> | 0 | V<sub>GG</sub> |
| Self | 0 | R<sub>S</sub> | 0 |
| Voltage-Divider | V<sub>DD</sub>·R<sub>2</sub>/(R<sub>1</sub>+R<sub>2</sub>) | R<sub>S</sub> | a |
| Drain-to-Gate Feedback (Source grounded) | V<sub>DD</sub> | R<sub>D</sub> | V<sub>D</sub> (≈ V<sub>D</sub> เพราะ I<sub>G</sub> ≈ 0) |

### 5.3 ขั้นตอนแก้

1. **Cutoff check:** ถ้า `a − Vt ≤ 10⁻¹²` → I<sub>D</sub> = 0, V<sub>GS</sub> = a (จบ; จุด Q อยู่ที่ (a, 0) บนแกน V<sub>GS</sub>–I<sub>D</sub>)
2. **m = 0 (Fixed):** V<sub>GS</sub> = a, I<sub>D</sub> = k(a − V<sub>t</sub>)²
3. **m > 0:** แทน V<sub>GS</sub> = a − m·I<sub>D</sub> ใน I<sub>D</sub> = k(V<sub>GS</sub> − V<sub>t</sub>)² แล้วจัดรูปเป็นสมการกำลังสองใน V<sub>GS</sub>:
   ```text
   A·VGS² + B·VGS + C = 0
   A = m·k
   B = 1 − 2·m·k·Vt
   C = m·k·Vt² − a
   D = B² − 4AC = 1 + 4·m·k·(a − Vt)   (> 0 เสมอเมื่อ a > Vt)
   ```
   รากที่เลือก (physical root) คือ `VGS = (−B + √D)/(2A)`; รากอีกตัว `(−B − √D)/(2A)` อยู่ต่ำกว่า V<sub>t</sub> และถูกตัดทิ้ง
   **เหตุผล:** ให้ f(V<sub>GS</sub>) = k(V<sub>GS</sub>−V<sub>t</sub>)² + (V<sub>GS</sub>−a)/m ซึ่งเป็นพาราโบลาหงาย; f(V<sub>t</sub>) = (V<sub>t</sub>−a)/m < 0 และ f(a) = k(a−V<sub>t</sub>)² > 0 ดังนั้นรากทั้งสองอยู่คนละฟากของ V<sub>t</sub> → รากที่มากกว่าคือรากเดียวที่อุปกรณ์นำกระแสจริง
4. I<sub>D</sub> = k(V<sub>GS</sub> − V<sub>t</sub>)²
5. **โหนด:** V<sub>S</sub> = I<sub>D</sub>R<sub>S</sub> (0 ถ้าไม่มี R<sub>S</sub>), V<sub>D</sub> = V<sub>DD</sub> − I<sub>D</sub>R<sub>D</sub>, V<sub>DS</sub> = V<sub>D</sub> − V<sub>S</sub>
6. **ตรวจสถานะ** (§6)

> หมายเหตุ: เงื่อนไข `no_root` ถูกใส่เป็น guard ในโค้ด แต่ในทางคณิตศาสตร์ไม่สามารถเกิดขึ้นได้เมื่อ a > V<sub>t</sub> (D > 0 และรากมากกว่า V<sub>t</sub> เสมอ) จึงเป็น defensive branch

## 6. สถานะการทำงานและลำดับการตัดสิน

| ลำดับ | `status` | ป้ายใน UI | เงื่อนไข | `accepted` | การแสดงผล |
|---:|---|---|---|---|---|
| 1 | `input_invalid` | `INPUT_INVALID` (แดง) | ดู §7 | `false` | ล้างผล/กราฟ/สมการ; ไฮไลต์ช่องที่ผิด; แสดง `error` |
| 2 | `cutoff` | `CUTOFF` (amber) | `a − Vt ≤ 1e-12` | `false` (แต่ไม่ใช่ error) | แสดง I<sub>D</sub>=0, V<sub>GS</sub>=a, V<sub>DS</sub>=V<sub>D</sub>−V<sub>S</sub>; Q สี amber; กราฟยังวาดครบ |
| 3 | `forward_bias` | `NOT_VALID · FORWARD BIAS` (แดง) | `type === 'JFET' && VGS > 1e-9` | `false` | แสดงค่าที่แก้ได้แต่ติดป้าย "ยังไม่รับรองผล"; เส้นประแดงคือส่วนขยาย Shockley นอกขอบเขต |
| 4 | `not_saturation` | `NOT_VALID · REGION` (แดง) | `VDS < VGS − Vt − 1e-9` (รวม V<sub>DS</sub> < 0) | `false` | แสดงค่า + ป้าย "ยังไม่รับรองผล" + เหตุผลว่า V<sub>DS</sub> ต้อง ≥ เท่าใด |
| 5 | `no_root` | `NO_VALID_ROOT` (แดง) | รากทั้งสองไม่เกิน V<sub>t</sub> (guard) | `false` | ข้อความ "ไม่มี Physical Root" |
| 6 | `valid` | `MODEL_VALID` (เขียว) | ผ่านทุกข้อข้างต้น และโดยเฉพาะ `VDS ≥ VGS − Vt` | `true` | Q สีน้ำเงินเข้ม; ตรวจ Saturation ขึ้น ✓ |

- **Cutoff เป็นสถานะการทำงานที่ถูกต้อง** ตามแบบจำลอง (อุปกรณ์ไม่นำกระแส) ไม่ใช่ความผิดพลาด จึงใช้สี amber และไม่ขึ้น `MODEL_VALID`
- **d-MOSFET ที่ V<sub>GS</sub> > 0 ไม่ถือเป็น forward-bias error** (ต่างจาก JFET) — ตรวจเฉพาะ `type === 'JFET'`
- ค่าที่ได้ในกรณี `forward_bias`/`not_saturation` ถูกแสดงเพื่อการเรียนการสอน แต่ทุกจุด (ป้าย, สี, ข้อความ, กราฟ) ระบุชัดว่า **"ยังไม่รับรองผล"** และไม่มีทางถูกนับเป็น `MODEL_VALID`
- ความคลาดเคลื่อนที่ยอมรับ: 1e-9 สำหรับการเปรียบเทียบ Saturation และ 1e-12 สำหรับ Cutoff boundary เพื่อรองรับ floating point (เช่น EE07 ที่ V<sub>GG</sub>=V<sub>T</sub> = 2 V)

## 7. พารามิเตอร์ หน่วย และ Validation contract

ตรวจตามลำดับ; คืน `errorKey` เป็นชื่อพารามิเตอร์แรกที่ผิด

| ขั้น | เงื่อนไข | `errorKey` |
|---:|---|---|
| 1 | `(type, bias)` ต้องอยู่ใน `PARAM_KEYS` | `null` |
| 2 | ทุกพารามิเตอร์ที่วงจรต้องใช้ ต้องเป็นตัวเลขจำกัด (`typeof === 'number' && Number.isFinite`) | ชื่อช่องนั้น |
| 3 | V<sub>DD</sub> > 0 | `VDD` |
| 4 | R<sub>D</sub> > 0 | `RD` |
| 5 | R<sub>S</sub> > 0 (ถ้ามี) | `RS` |
| 6 | R<sub>G</sub> > 0 (ถ้ามี) | `RG` |
| 7 | R<sub>1</sub> > 0 (ถ้ามี) | `R1` |
| 8 | R<sub>2</sub> > 0 (ถ้ามี) | `R2` |
| 9 | อุปกรณ์: e-MOSFET → V<sub>T</sub> > 0, K > 0; อื่น ๆ → I<sub>DSS</sub> > 0, V<sub>P</sub> < 0 | `VT`/`K`/`IDSS`/`VP` |

| พารามิเตอร์ | หน่วย | ใช้ใน | หมายเหตุ |
|---|---|---|---|
| V<sub>DD</sub> | V | ทุกวงจร | แหล่งจ่าย Drain–Source รวม; ต้อง > 0 |
| V<sub>GG</sub> | V | Fixed | ค่าบวก/ลบได้ตามวงจร; ไม่มีข้อจำกัดเครื่องหมาย |
| R<sub>D</sub> | kΩ | ทุกวงจร | ต้อง > 0 (นิยาม Drain Load Line) |
| R<sub>S</sub> | kΩ | Self, Divider | ต้อง > 0 |
| R<sub>G</sub> | kΩ | Fixed, Self, Feedback | ต้อง > 0; ในอุดมคติ I<sub>G</sub> ≈ 0 → ไม่มีผลต่อ Q-point (แสดงเป็นหมายเหตุในผลและสมการ) |
| R<sub>1</sub>, R<sub>2</sub> | kΩ | Divider | ต้อง > 0 |
| I<sub>DSS</sub> | mA | JFET, d-MOSFET | ต้อง > 0 |
| V<sub>P</sub> | V | JFET, d-MOSFET | ต้อง < 0 (N-channel); V<sub>GS(off)</sub> |
| V<sub>T</sub> | V | e-MOSFET | ต้อง > 0 (N-channel enhancement) |
| K | mA/V² | e-MOSFET | ต้อง > 0 |

**หน่วย:** V, mA, kΩ → V = I(mA) × R(kΩ) โดยตรง; K ใน mA/V² ทำให้ I<sub>D</sub> ออกมาเป็น mA

## 8. การออกแบบกราฟ (inline SVG, viewBox 620×420)

### กราฟ A — Transfer Characteristic × Bias Line (แกน V<sub>GS</sub>–I<sub>D</sub>)

- **Transfer curve:** Shockley (JFET/d-MOSFET) หรือ Square-law (e-MOSFET) โดยใช้ `r.k`, `r.vt`
  - JFET: วาดเส้นทึบเฉพาะ V<sub>GS</sub> ≤ 0 (ขอบเขตที่รับรอง); ถ้า Q อยู่ที่ V<sub>GS</sub> > 0 จะวาดส่วนต่อเป็น **เส้นประแดง** และเฉดพื้นที่ V<sub>GS</sub> > 0 พร้อมข้อความ "VGS > 0 นอกขอบเขต JFET" เพื่อให้เห็นว่า Q อยู่บนเส้นต่อนอกขอบเขต ไม่ใช่คำตอบที่รับรอง
  - d-MOSFET: วาดต่อเนื่องรวม V<sub>GS</sub> บวก
  - e-MOSFET: วาดเฉพาะ V<sub>GS</sub> > V<sub>T</sub>; เส้นตั้ง V<sub>T</sub> เป็นเส้นอ้างอิง
- **Bias Line:** `I_D = (a − V_GS)/m` สำหรับ m > 0; ถ้า m = 0 (Fixed) เป็น **เส้นตั้ง** `V_GS = a`
- **ขอบเขตแกน:** เลือกช่วง V<sub>GS</sub> ให้เห็น V<sub>t</sub>, 0, Q และคำตอบ ไม่ดึงค่า a ที่อาจใหญ่ (เช่น V<sub>DD</sub> ใน Feedback) เข้ามาทั้งหมด เพื่อไม่ให้สเกลกราฟเสีย
- **Q marker:** จุดสีตามสถานะ (น้ำเงิน = ผ่าน, amber = Cutoff, แดง = ยังไม่รับรอง) + เส้นไกด์ไปยังแกน + ป้าย `Q (VGS, ID)` และป้ายกำกับสถานะเมื่อไม่ใช่ valid

### กราฟ B — DC Drain Load Line (แกน V<sub>DS</sub>–I<sub>D</sub>)

- สมการ `V_DS = V_DD − I_D(R_D + R_S)` → `I_D = (V_DD − V_DS)/(R_D + R_S)`
- จุดตัดแกน: `(0 V, V_DD/(R_D+R_S))` และ `(V_DD, 0 mA)`
- วาง Q ที่ `(r.VDS, r.ID)`; ถ้า Q อยู่นอกช่วง (เช่น V<sub>DS</sub> < 0 ในกรณี forward bias) จะขยายขอบเขตซ้ายของแกนให้เห็น Q และวาดส่วนของเส้นโหลดที่ V<sub>DS</sub> < 0 เป็น **เส้นประแดง** พร้อมเฉดพื้นที่และป้าย "VDS < 0" — เพื่อแยกให้เห็นว่าจุดนั้นอยู่นอกย่านทำงานปกติ/Saturation
- แกน I<sub>D</sub> คำนวณจากค่าสูงสุดของจุดตัดแกนและ Q เพื่อไม่ให้จุด Q หลุดกรอบ
- กราฟ A และ B ใช้ Q จากออบเจกต์ผลลัพธ์เดียวกัน ไม่มีการประมาณแยกส่วน

### หลักการแสดงสี/สัญลักษณ์

| องค์ประกอบ | สี/รูปแบบ |
|---|---|
| Transfer Curve | teal `#0f766e` (เส้นทึบ), ส่วนต่อนอกขอบเขต JFET = แดงเส้นประ |
| Bias Line | ส้มน้ำตาล `#c2410c` |
| DC Drain Load Line | น้ำเงินอมเทา `#3b5f9c` (ส่วน V<sub>DS</sub> < 0 = แดงเส้นประ) |
| Q-point | น้ำเงินเข้ม `#10365c` (valid) · amber `#b45309` (cutoff) · แดง `#b42318` (ยังไม่รับรอง) |
| Threshold V<sub>P</sub>/V<sub>T</sub> | เส้นประเทา + ป้ายค่า |

## 9. โครงสร้าง UI

- **Hero** — ชื่อ Lab, คำอธิบายสั้น, chips สรุปขอบเขต, ลิงก์ Lab 05
- **ตั้งค่าวงจร** — preset (`EE01–EE09` + 4 สถานการณ์สาธิต), เลือกชนิด FET, เลือกไบอัส (ตัวเลือกเปลี่ยนตามชนิด FET), ช่องอินพุตพร้อมหน่วย, หมายเหตุสมการ/ขอบเขตของอุปกรณ์, ปุ่มคำนวณใหม่/รีเซ็ต
- **วงจรไบอัส (Schematic)** — SVG แยกสัญลักษณ์ JFET / d-MOSFET (ช่องต่อเนื่อง) / e-MOSFET (ช่องขาด 3 ขีด) และแยกการต่อ R<sub>G</sub>, R<sub>D</sub>, R<sub>S</sub>, R<sub>1</sub>, R<sub>2</sub>, V<sub>GG</sub> ตามไบอัส; แสดงค่าองค์ประกอบและพารามิเตอร์อุปกรณ์
- **ผล Q-Point & Operating Status** — ป้ายสถานะ, ข้อความอธิบาย, การ์ด I<sub>DQ</sub>/V<sub>GSQ</sub>/V<sub>DSQ</sub>, ตารางโหนด V<sub>G</sub>/V<sub>S</sub>/V<sub>D</sub>/Device/Bias/k, แถวตรวจ Saturation, หมายเหตุ R<sub>G</sub>
- **กราฟวิศวกรรม** — กราฟ A, B พร้อม legend และคำบรรยายที่สร้างจากค่า Q จริง
- **สมการและการแทนค่า** — 4 การ์ด: (1) สมการอุปกรณ์ (2) สมการไบอัส (3) แก้สมการและเลือกราก (4) แรงดันโหนด & ตรวจ Operating Region
- **หลักการที่ควรสังเกต** — 3 การ์ดแนวคิด + `<details>` ขอบเขตแบบจำลอง/สถานะ
- **Footer** — เครดิตและหมายเหตุไฟล์เดียว

**Responsive:** จอ ≥ 1141px = workspace 3 คอลัมน์ + กราฟ 2 คอลัมน์; 1061–1140px = กราฟ 1 คอลัมน์ (กันกราฟล้น); ≤ 1060px = workspace 2 คอลัมน์และผลลัพธ์เต็มแถวล่าง; ≤ 700px = คอลัมน์เดียว; จอแคบมากกราฟเลื่อนแนวนอนได้ (`min-width: 500px` ใน `.chart-scroll`); มี `@media print`

## 10. กลยุทธ์การทดสอบ

1. **Independent math model — `tests/verify_math.py`** (Python, ไม่มี dependency ภายนอก)
   - แก้สมการด้วย **bisection 200 ขั้น** บน f(V<sub>GS</sub>) = k(V<sub>GS</sub>−V<sub>t</sub>)² + (V<sub>GS</sub>−a)/m แล้วตรวจสอบไขว้กับรากจากสมการกำลังสอง
   - ตรวจ device law, bias line, KVL, โหนด, เงื่อนไข Saturation และลำดับการตัดสินสถานะ
   - ตรวจว่า `REF_CASES`/`DEMOS` ใน `index.html` ไม่คลาดเคลื่อนจากข้อมูลวงจรที่คาดหวัง
   - ทดสอบ 9 กรณีอ้างอิง, 4 สถานการณ์สาธิต, 10 กรณีขอบเขตเพิ่มเติม (Cutoff 6 แบบ, Region ไม่ผ่าน, Forward bias, d-MOSFET V<sub>GS</sub> > 0, Self-bias R<sub>S</sub> สูงมาก), 23 อินพุตไม่ถูกต้อง และสุ่ม 135 วงจร (seed คงที่ 20261222) ครอบคลุม 9 คู่ device/bias
2. **JS ↔ Python cross-check — `tests/js_results.json`**
   - เก็บผลของ `solveCircuit` จากหน้าเว็บจริงใน Chromium จำนวน 181 วงจร (9 ref + 4 demos + 10 extra + 23 invalid + 135 random)
   - `verify_math.py` นำเข้าไฟล์นี้และเทียบค่า `status`, `accepted`, `errorKey`, `ID`, `VGS`, `VDS`, `VG`, `VS`, `VD`, `regionMin`, `k`, `a`, `m` กับโมเดล Python (tolerance relative 1e-7 / absolute 1e-9) — ต้องตรงทุกวงจร
   - วิธีสร้างใหม่: `python tests/verify_math.py --write-cases cases.json` แล้วเสิร์ฟโฟลเดอร์ผ่าน HTTP server, เปิด `index.html` ในเบราว์เซอร์ และรัน `solveCircuit` กับทุกกรณีแล้วส่งผลกลับเป็น JSON (รายละเอียดใน `docs/validation.md` §8)
3. **Browser checks** (ทำมือ/อัตโนมัติผ่าน browser evaluate)
   - เปลี่ยน preset ทั้ง 13 รายการ: ไม่มี `NaN`/`undefined` ในข้อความ, กราฟ A/B มี Q marker, สมการครบ 4 การ์ด, ไม่มี console error
   - ทดสอบ interaction: แก้ R<sub>S</sub>, V<sub>DD</sub>, ลบช่อง R<sub>D</sub>, ใส่ V<sub>P</sub> เป็นบวก, เปลี่ยนชนิด FET/ไบอัส → สถานะ/กราฟ/ไฮไลต์ช่องผิดถูกต้อง
   - ตรวจภาพหน้าจอจริงใน `docs/screenshots/`

## 11. ข้อจำกัดและทางเลือกการออกแบบ

- แบบจำลอง DC อุดมคติเท่านั้น: I<sub>G</sub> = 0, ไม่มี AC/coupling/bypass, ไม่มีความต้านทานภายในแหล่งจ่าย, ไม่มีอุณหภูมิ/channel-length modulation/breakdown
- สมการ Shockley/square-law ใช้เฉพาะย่าน Saturation; ย่าน Ohmic/Triode อยู่นอกขอบเขต (กรณี V<sub>DS</sub> ไม่ถึงเกณฑ์จะรายงาน `NOT_VALID · REGION` พร้อมเหตุผล)
- JFET ถูกจำกัด V<sub>GS</sub> ≤ 0 ตามขอบเขตใบงาน; d-MOSFET อนุญาต V<sub>GS</sub> บวก; e-MOSFET ไม่มี Self-Bias และ JFET/d-MOSFET ไม่มี Feedback ในชุด EE01–EE09
- ค่า R<sub>G</sub> ต้อง > 0 ตาม validation แต่ในอุดมคติไม่มีผลต่อ Q-point (แสดงหมายเหตุชัดเจนเพื่อไม่ให้เข้าใจผิด)
- ไม่มี persistence/บันทึก state ภายนอก: รีเฟรชหน้าแล้วกลับไปที่ EE02 (ค่าเริ่มต้น)
