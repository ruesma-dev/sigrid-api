<!-- specs/F-025-albaran-iva-por-linea/verificacion_manual.md -->
# F-025 · Verificación manual (R26; T17-T18)

Los comandos exactos de design §V. El resultado de cada paso (salidas, lo que no cuadre) se anota en
`progress/verificacion_F-025.md`.

**Cuándo y quién.** Todo después de la revisión aprobada (T16) y del despliegue, que lanza el **humano** (`func
publish`, con el prefijo `!`). F-025 no trae App Settings nuevas. Las lecturas y las previas (V1-V4) las lanza el
**líder** con autorización del humano para esa sesión; la grabación (V5), el **humano**, con autorización expresa para
esa escritura. Todo desde PowerShell 5.1, contra la API desplegada; nada por SQL directo. **Nunca `DELETE`**: lo grabado
se anula desde la UI de Sigrid.

**Sin secretos.** Ni la URL ni la clave ni los nombres de los recursos se escriben en ningún fichero: van en variables
de entorno de la consola.

```powershell
$env:SIGRID_API_APP = "<nombre de la Function App>"; $env:SIGRID_API_RG = "<su grupo de recursos>"
$env:SIGRID_API_BASE_URL = "<URL base de la Function App>"
$env:SIGRID_API_FUNCTION_KEY = az functionapp keys list --name $env:SIGRID_API_APP --resource-group $env:SIGRID_API_RG --query "functionKeys.default" -o tsv
```

## V0 · Setup

`Leer` lee por `sql/read` y **para si viene `truncated`**; `Q` imprime; `Fila` da la primera fila (un array, por
posición); `Llamar` llama a una ruta y, si responde 400, devuelve el cuerpo; `Lineas` resume las líneas de respuesta;
`Dcapro` las columnas de `dcapro` que mira F-025.

```powershell
$base = $env:SIGRID_API_BASE_URL; $headers = @{ "x-functions-key" = $env:SIGRID_API_FUNCTION_KEY }
function Leer($sql, $p = @(), $max = 1000) {
  $b = @{ database = "ruesma"; sql = $sql; parameters = $p; max_rows = $max } | ConvertTo-Json -Depth 5
  $r = Invoke-RestMethod -Uri "$base/api/sql/read" -Method Post -Headers $headers -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($b))
  if ($r.truncated) { throw "Lectura truncada: no vale" }; $r }
function Q($sql, $p = @()) { Leer $sql $p | ConvertTo-Json -Depth 8 }
function Fila($sql, $p = @()) { (Leer $sql $p).rows[0] }
function Llamar($ruta, $cuerpo) {
  $b = $cuerpo | ConvertTo-Json -Depth 6
  try { Invoke-RestMethod -Uri "$base/api/$ruta" -Method Post -Headers $headers -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($b)) }
  catch { $_.ErrorDetails.Message } }
function Lineas($r) { $r.lineas | Select-Object indice, referencia_linea, ctrpro_ide, cantidad, precio, total, iva_cuota | Format-Table }
function Dcapro($r) { $r.filas.dcapro | Select-Object refent, linoriide, ivaide, tot, ivacuo, natide, cueide, anexo, med, canmed, envide, vmg | Format-Table }
```

**Tras desplegar, antes que nada:** una previa de `sigrid/albaran` **sin** `iva` (la de F-015 V2, por ejemplo): la
respuesta no trae ninguna clave nueva (ni `iva` en las líneas) y cada `filas.dcapro[]` lleva las 71 columnas
(`($r.filas.dcapro[0].PSObject.Properties | Measure-Object).Count` = 71).

## V1 · Lecturas

**V1a · Catálogo de IVA de la empresa 1** (M113). Columnas: 0 `ide`, 1 `cod`, 2 `fecbaj`, 3 tasa:

```powershell
$ivas = (Leer "SELECT c.ide, c.cod, c.fecbaj, i.iva FROM dbo.con c JOIN dbo.iva i ON i.ide = c.ide WHERE c.tip = ? AND c.emp = ? ORDER BY c.cod" @(23, 1)).rows
$ivas | ForEach-Object { $_ -join " | " }
function Iva($cod) { $ivas | Where-Object { "$($_[1])".Trim() -eq $cod } | Select-Object -First 1 }
$I21 = Iva "I21"; $I10 = Iva "I10"; $I0 = Iva "i0"; $I21; $I10; $I0
```

Se mira: `I21` con `ide` 777740 y tasa 0,21, vigente (`fecbaj` 0); `I10` a 0,10; `i0` a 0; ningún `I99`.

**V1b · Las líneas de `AC26/34206`** (la sin vincular al 0 % de una `PREV_`, M109). Columnas: 0 `pos`, 1 producto,
2 `ivaide`, 3 `ivacuo`, 4 `tot`, 5 `res`, 6 `unimed`, 7 `can`, 8 `pre`, 9 `dca.entide`, 10 `dca.entcif`, 11 obra cod:

```powershell
$S = (Leer "SELECT p.pos, pc.cod, p.ivaide, p.ivacuo, p.tot, p.res, p.unimed, p.can, p.pre, d.entide, d.entcif, o.cod FROM dbo.dcapro p JOIN dbo.dca d ON d.ide = p.docide JOIN dbo.con c ON c.ide = d.ide JOIN dbo.con o ON o.ide = d.obride JOIN dbo.con pc ON pc.ide = p.proide WHERE c.tip = ? AND c.cod = ? ORDER BY p.pos" @(14, "AC26/34206")).rows
$S | ForEach-Object { $_ -join " | " }; $S0 = $S[0]
```

Se mira: el proveedor (`entide` 1550182), el producto `MA9999` y el `ivaide` de `i0` en las 5 líneas.

**V1c · Las vinculadas de `AC26/34110`** (la vinculada con `med`/`natide` de otra línea, M110-M111). Columnas: 0
`pos`, 1 `linoriide`, 2 `natide`, 3 `cueide`, 4 `anexo`, 5 `DATALENGTH(med)`, 6 `canmed`, 7-9 `natide`, `cueide` y
`anexo` del `ctrpro`, 10 `ctrpro.ivaide`, 11 `ctrpro.pre`, 12 `ctr.ide`, 13 contrato cod, 14 obra cod, 15 `entcif`:

```powershell
$V = (Leer "SELECT p.pos, p.linoriide, p.natide, p.cueide, p.anexo, DATALENGTH(p.med), p.canmed, k.natide, k.cueide, k.anexo, k.ivaide, k.pre, t.ide, ct.cod, o.cod, d.entcif FROM dbo.dcapro p JOIN dbo.dca d ON d.ide = p.docide JOIN dbo.con c ON c.ide = d.ide JOIN dbo.ctrpro k ON k.ide = p.linoriide JOIN dbo.ctr t ON t.ide = k.docide JOIN dbo.con ct ON ct.ide = t.ide JOIN dbo.con o ON o.ide = d.obride WHERE c.tip = ? AND c.cod = ? AND p.docoritip = ? ORDER BY p.pos" @(14, "AC26/34110", 44)).rows
$V | ForEach-Object { $_ -join " | " }; $V0 = $V[0]
```

Se mira: `ctr.ide` 2850656 y al menos una línea con `med` (columna 5 no vacía) o `natide`/`anexo` distintos de los de su
`ctrpro` (columnas 2 y 4 frente a 7 y 9).

Si alguna lectura no devuelve fila, se anota y se para: no se inventa el caso.

## V2 · Previas sin vincular con el proveedor de `AC26/34206`

```powershell
function CuerpoS($ref, $iva) {
  $l = @{ referencia_linea = "1"; producto = "$($S0[1])".Trim(); descripcion = "$($S0[5])".Trim(); unidad = "$($S0[6])".Trim(); cantidad = $S0[7]; precio = $S0[8] }
  if ($iva) { $l.iva = $iva }
  @{ database = "ruesma"; cod_obra = "$($S0[11])".Trim(); cif_proveedor = "$($S0[10])".Trim(); usu = "prueba"
     referencia_externa = $ref; su_referencia = $ref; commit = $false; lineas = @($l) } }
$s1 = Llamar "sigrid/albaran" (CuerpoS "ALB-prueba-F025-1" "I21")
$s2 = Llamar "sigrid/albaran" (CuerpoS "ALB-prueba-F025-2" $null)
$s3 = Llamar "sigrid/albaran" (CuerpoS "ALB-prueba-F025-3" "I99")
foreach ($r in @($s1, $s2)) { $r.estado; Lineas $r; Dcapro $r; $r.filas.dca | Select-Object totbas, totiva, totdoc, tot; $r.lineas.avisos }
$s3
```

Se mira: **s1** `previsto`, `ivaide` = `$I21[0]` (777740), `ivacuo` = round(`tot`·0,21, 2), `totiva`/`totdoc` con esa
cuota, sin `iva_de_otro_proveedor` ni `producto_sin_historico`, y las 12 columnas de R13 (`envide`, `vmg`…) a 0 o
vacías; **s2** (sin `iva`, D4) como hoy: el `ivaide` de la última línea del producto de ese proveedor (en la medición,
el de `i0`, `$I0[0]`); **s3** 400 `lineas_no_validas` con `iva_no_valido` en `details.lineas` (y el código pedido en el
mensaje).

## V3 · Previas vinculadas contra el contrato de `AC26/34110`

```powershell
function CuerpoV($ref, $iva) {
  $l = @{ referencia_linea = "1"; ctrpro_ide = $V0[1]; cantidad = 1; precio = $V0[11] }
  if ($iva) { $l.iva = $iva }
  @{ database = "ruesma"; cod_obra = "$($V0[14])".Trim(); cod_contrato = "$($V0[13])".Trim(); cif_proveedor = "$($V0[15])".Trim()
     usu = "prueba"; referencia_externa = $ref; su_referencia = $ref; commit = $false; lineas = @($l) } }
$v1 = Llamar "sigrid/albaran" (CuerpoV "ALB-prueba-F025-4" $null)
$v2 = Llamar "sigrid/albaran" (CuerpoV "ALB-prueba-F025-5" "I10")
foreach ($r in @($v1, $v2)) { $r.estado; Lineas $r; Dcapro $r; $r.lineas.avisos }
```

Se mira: **v1** `previsto`, `med` vacío, `canmed` 0, `natide`/`cueide`/`anexo` = los del `ctrpro` (`$V0[7]`, `$V0[8]`,
`$V0[9]`), `ivaide` = `$V0[10]` y **sin** `producto_sin_historico`; **v2** `ivaide` = `$I10[0]`, `ivacuo` al 10 % y el
aviso `iva_distinto_del_contrato` (con `I10` y el `ivaide` del `ctrpro` en el mensaje) si `$V0[10]` ≠ `$I10[0]`; sin
aviso si coinciden. Pueden salir además `sin_partida_en_linea_con_partida` y `supera_pendiente`, ajenos a F-025: se
anotan y no cuentan como fallo.

## V4 · Previa de proforma de mes con `med` en la obra 0678

Una proforma del escritorio de la 0678 con vinculadas con `med` (M110). Columnas: 0 `ctr.ide`, 1 contrato cod, 2 obra
cod, 3 `ide` de la proforma, 4 `fec`; y sus vinculadas (0 `ctrpro.ide`, 1 `ctrpro.pre`, 2 `can`, 3 `res`):

```powershell
$P = Fila "SELECT TOP 1 t.ide, ct.cod, o.cod, d.ide, cd.fec FROM dbo.dca d JOIN dbo.con cd ON cd.ide = d.ide JOIN dbo.ctr t ON t.ide = d.ctride JOIN dbo.con ct ON ct.ide = t.ide JOIN dbo.con o ON o.ide = t.obride WHERE cd.tip = ? AND cd.cod LIKE ? AND d.cla = ? AND o.tip = ? AND o.cod = ? AND EXISTS (SELECT 1 FROM dbo.dcapro p WHERE p.docide = d.ide AND p.docoritip = ? AND p.med IS NOT NULL) ORDER BY cd.fec DESC, cd.ide DESC" @(14, "PROF%", 141, 42, "0678", 44)
$lineasP = (Leer "SELECT k.ide, k.pre, p.can, p.res FROM dbo.dcapro p JOIN dbo.ctrpro k ON k.ide = p.linoriide WHERE p.docide = ? AND p.docoritip = ? AND p.can <> ? ORDER BY p.pos, p.ide" @($P[3], 44, 0)).rows
$lin = @(); $mes = [decimal]0; $i = 0
foreach ($l in $lineasP) { $i++; $d = "$($l[3])".Trim(); if (-not $d) { $d = "-" }; if ($d.Length -gt 128) { $d = $d.Substring(0, 128) }
  $lin += @{ referencia_linea = "V$i"; ctrpro_ide = $l[0]; cantidad = $l[2]; precio = $l[1]; descripcion = $d }
  $mes += [math]::Round([decimal]$l[2] * [decimal]$l[1], 2, [MidpointRounding]::AwayFromZero) }
$p = Llamar "sigrid/proforma" @{ database = "ruesma"; usu = "prueba"; referencia_externa = "PRF-prueba-F025-1"; cod_obra = $P[2]
  cod_contrato = $P[1]; periodo = [int]"$($P[4])".Substring(0, 6); importe_mes = [double]$mes; otra_del_mes = $true; commit = $false; lineas = $lin }
$p.estado; Lineas $p; Dcapro $p; $p.avisos
```

Se mira: `previsto` y **todas** las vinculadas con `med` vacío y `canmed` 0, y `natide`/`cueide`/`anexo` los de su
`ctrpro` (se pueden leer con `Q "SELECT ide, natide, cueide, anexo FROM dbo.ctrpro WHERE ide = ?" @(<ctrpro_ide>)`);
sin `producto_sin_historico`. Con `iva` en una línea, la proforma da 400 sin código (no hace falta probarlo en real: lo
cubre `tests/test_f025_proforma.py`).

## V5 · Grabación (T18; el humano, con autorización expresa para esta escritura)

**La obra y el proveedor los fija el humano antes de autorizar**; no se graba con el proveedor de `AC26/34206` salvo
que él lo diga. Primero, la previa de ese cuerpo (`commit:false`), igual que V2 s1. Después, el mismo cuerpo con
`commit:true`:

```powershell
$cuerpoG = CuerpoS "ALB-prueba-F025-6" "I21"
$cuerpoG.cod_obra = "<obra que fija el humano>"; $cuerpoG.cif_proveedor = "<CIF del proveedor que fija el humano>"
$g0 = Llamar "sigrid/albaran" $cuerpoG; $g0.estado; Lineas $g0; Dcapro $g0; $g0.lineas.avisos   # previa: `previsto`, nada escrito
$cuerpoG.commit = $true
$g = Llamar "sigrid/albaran" $cuerpoG
$g.estado; $g.con_ide; $g.cod; Lineas $g; Dcapro $g
Q "SELECT ide, pos, ivaide, tot, ivacuo, natide, cueide, anexo, canmed, DATALENGTH(med) AS med, envide, vmg FROM dbo.dcapro WHERE docide = ? ORDER BY pos" @($g.con_ide)
Q "SELECT totbas, totiva, totdoc, tot, synckey FROM dbo.dca WHERE ide = ?" @($g.con_ide)
```

Se mira: `creado`; `ivaide` = `$I21[0]`, `ivacuo` y `totiva` al 21 %, las filas leídas iguales a las de la respuesta y a
las de la previa. **Revisión en la UI de Sigrid**: el IVA de la línea es el 21 % y los totales cuadran; abrir la línea y
cerrarla **sin cambiar nada** y releer la `dcapro` de arriba: no debe haber recalculado nada. Repetición, el mismo
cuerpo:

```powershell
$h = Llamar "sigrid/albaran" $cuerpoG
$h.estado; $h.con_ide; Lineas $h
Q "SELECT COUNT(*) AS n FROM dbo.dca WHERE synckey = ?" @("ALB-prueba-F025-6")
```

Se mira: `idempotente`, el mismo `con_ide` y una sola fila. Después, **anularlo desde la UI de Sigrid** (nunca
`DELETE`) y comprobar en lectura que no queda nada (0, 0 y 0):

```powershell
Q "SELECT COUNT(*) AS n FROM dbo.con WHERE ide = ?" @($g.con_ide)
Q "SELECT COUNT(*) AS n FROM dbo.dcapro WHERE docide = ?" @($g.con_ide)
Q "SELECT COUNT(*) AS n FROM dbo.dca WHERE synckey = ?" @("ALB-prueba-F025-6")
```

Tras V5, el líder avisa a albaranes (sus F-128 y F-129) y a proformas de que F-025 está desplegada (T18).
