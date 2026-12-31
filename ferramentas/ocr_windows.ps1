# Lê a imagem de cada página de um PDF ou de uma foto com o leitor de texto do próprio Windows 10 ou 11.
# Uso: powershell -NoProfile -ExecutionPolicy Bypass -File ocr_windows.ps1 entrada.(pdf|jpg|png) saida.txt [-SemCortar] [-De N] [-Ate M]
# Não instala nada e não manda a imagem para lugar nenhum. Precisa do Windows PowerShell, o que já vem no sistema.
param(
  [Parameter(Mandatory = $true, Position = 0)][string]$Entrada,
  [Parameter(Mandatory = $true, Position = 1)][string]$Saida,
  [switch]$SemCortar,
  [int]$De = 1,
  [int]$Ate = 0
)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false

function Sair($aviso) { [Console]::Error.WriteLine($aviso); exit 1 }

try {
  Add-Type -AssemblyName System.Runtime.WindowsRuntime
  $null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
  $null = [Windows.Data.Pdf.PdfDocument, Windows.Data.Pdf, ContentType = WindowsRuntime]
  $null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
  $null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics, ContentType = WindowsRuntime]
  $null = [Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics, ContentType = WindowsRuntime]
  $null = [Windows.Storage.Streams.InMemoryRandomAccessStream, Windows.Storage.Streams, ContentType = WindowsRuntime]
  $null = [Windows.Globalization.Language, Windows.Foundation, ContentType = WindowsRuntime]
} catch { Sair 'Este Windows não tem o leitor de texto. Ele existe do Windows 10 em diante' }

# O PowerShell não espera sozinho as tarefas do Windows: estas duas funções esperam
$metodos = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 }
$comResultado = ($metodos | Where-Object { $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
$semResultado = ($metodos | Where-Object { $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction' })[0]
function Esperar($tarefa, [Type]$tipo) {
  $t = $comResultado.MakeGenericMethod($tipo).Invoke($null, @($tarefa))
  $t.GetAwaiter().GetResult()
}
function EsperarFim($tarefa) { $semResultado.Invoke($null, @($tarefa)).GetAwaiter().GetResult() | Out-Null }

$leitor = $null
foreach ($lingua in 'pt-BR', 'pt-PT') {
  $leitor = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage((New-Object Windows.Globalization.Language $lingua))
  if ($leitor) { break }
}
if (-not $leitor) {
  $leitor = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
  if (-not $leitor) { Sair 'Falta o português no leitor do Windows: Configurações, Hora e idioma, Idioma, Adicionar Português (Brasil)' }
  [Console]::Error.WriteLine("Sem o português instalado, li em $($leitor.RecognizerLanguage.DisplayName): os acentos podem sair errados. Para resolver: Configurações, Hora e idioma, Idioma, Adicionar Português (Brasil)")
}
$maximo = [int][Windows.Media.Ocr.OcrEngine]::MaxImageDimension

# Lê um pedaço da imagem, já virada para cima e no tamanho que o leitor aceita
function LerPedaco($decodificador, [double]$x, [double]$largura) {
  $w = [double]$decodificador.OrientedPixelWidth; $h = [double]$decodificador.OrientedPixelHeight
  $escala = [Math]::Min(1.0, $maximo / [Math]::Max($largura * $w, $h))
  $t = New-Object Windows.Graphics.Imaging.BitmapTransform
  # o corte e o tamanho valem antes de virar a foto: com a foto deitada, largura e altura trocam
  $deitada = $decodificador.PixelWidth -ne $decodificador.OrientedPixelWidth
  $t.ScaledWidth = [uint32][Math]::Max(1, [Math]::Floor($decodificador.PixelWidth * $escala))
  $t.ScaledHeight = [uint32][Math]::Max(1, [Math]::Floor($decodificador.PixelHeight * $escala))
  if ($largura -lt 1) {
    $corte = New-Object Windows.Graphics.Imaging.BitmapBounds
    $ew = [Math]::Floor($w * $escala); $eh = [Math]::Floor($h * $escala)
    $corte.X = [uint32][Math]::Floor($x * $ew); $corte.Y = 0
    $corte.Width = [uint32][Math]::Floor($largura * $ew); $corte.Height = [uint32]$eh
    $t.Bounds = $corte
  }
  $foto = Esperar ($decodificador.GetSoftwareBitmapAsync([Windows.Graphics.Imaging.BitmapPixelFormat]::Bgra8, [Windows.Graphics.Imaging.BitmapAlphaMode]::Premultiplied, $t,
      [Windows.Graphics.Imaging.ExifOrientationMode]::RespectExifOrientation, [Windows.Graphics.Imaging.ColorManagementMode]::DoNotColorManage)) ([Windows.Graphics.Imaging.SoftwareBitmap])
  try {
    $r = Esperar ($leitor.RecognizeAsync($foto)) ([Windows.Media.Ocr.OcrResult])
    ($r.Lines | ForEach-Object { $_.Text }) -join "`n"
  } finally { $foto.Dispose() }
}

function LerImagem($fluxo, [bool]$cortar) {
  $d = Esperar ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($fluxo)) ([Windows.Graphics.Imaging.BitmapDecoder])
  # livro aberto: metade esquerda, depois metade direita (salvo com -SemCortar)
  if ($cortar -and $d.OrientedPixelWidth -gt $d.OrientedPixelHeight) { "$(LerPedaco $d 0 0.5)`n$(LerPedaco $d 0.5 0.5)`n" }
  else { "$(LerPedaco $d 0 1)`n" }
}

$paginas = New-Object System.Collections.Generic.List[string]
$falhas = 0; $erro = ''
try { $arquivo = Esperar ([Windows.Storage.StorageFile]::GetFileFromPathAsync($Entrada)) ([Windows.Storage.StorageFile]) }
catch { Sair "O Windows não conseguiu abrir $Entrada" }

if ([IO.Path]::GetExtension($Entrada) -eq '.pdf') {
  try { $livro = Esperar ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($arquivo)) ([Windows.Data.Pdf.PdfDocument]) }
  catch { Sair 'O Windows não conseguiu abrir este PDF. Ele pode ter senha' }
  $fim = [int]$livro.PageCount
  if ($Ate -gt 0) { $fim = [Math]::Min($fim, $Ate) }
  if ($De -gt $fim) { Sair "O PDF tem $($livro.PageCount) páginas" }
  for ($i = $De - 1; $i -lt $fim; $i++) {
    $texto = ''; $pagina = $null; $fluxo = $null
    try {
      $pagina = $livro.GetPage($i)
      $fluxo = New-Object Windows.Storage.Streams.InMemoryRandomAccessStream
      $como = New-Object Windows.Data.Pdf.PdfPageRenderOptions
      $maior = [Math]::Max($pagina.Size.Width, $pagina.Size.Height)
      $como.DestinationWidth = [uint32][Math]::Max(1, [Math]::Floor($pagina.Size.Width * [Math]::Min(3000 / $pagina.Size.Width, $maximo / $maior)))
      EsperarFim ($pagina.RenderToStreamAsync($fluxo, $como))
      $texto = LerImagem $fluxo (-not $SemCortar)
    } catch { $falhas++; $erro = $_.Exception.GetBaseException().Message }
    finally { if ($fluxo) { $fluxo.Dispose() }; if ($pagina) { $pagina.Dispose() } }
    $paginas.Add([string]$texto)
  }
} else {
  $fluxo = $null
  try {
    $fluxo = Esperar ($arquivo.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    $paginas.Add([string](LerImagem $fluxo $false))
  } catch { Sair "O Windows não conseguiu abrir esta imagem: $($_.Exception.GetBaseException().Message)" }
  finally { if ($fluxo) { $fluxo.Dispose() } }
}

if ($falhas -gt 0) { [Console]::Error.WriteLine("$falhas páginas não foram lidas. $erro") }
if ($falhas -gt 0 -and $falhas -eq $paginas.Count) { Sair 'O leitor do Windows não funcionou. Nada foi gravado' }
[IO.File]::WriteAllText($Saida, ($paginas -join "`n`f`n"), (New-Object System.Text.UTF8Encoding $false))
