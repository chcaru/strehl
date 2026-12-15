# Review of lane avif-exif: decode AVIF files with Windows Imaging Component (the HEIF and AV1
# extensions), as Windows Photos and Explorer thumbnails would. Prints one line per file: whether WIC
# opened it, its size and pixel format, and a SHA-256 of the decoded pixels as 8-bit BGRA.
#   pwsh -NoProfile -File wic.ps1 FILE...
param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Files)
Add-Type -AssemblyName PresentationCore
Add-Type -AssemblyName WindowsBase
foreach ($f in $Files) {
    try {
        $stream = [IO.File]::OpenRead($f)
        try {
            $dec = [Windows.Media.Imaging.BitmapDecoder]::Create($stream,
                [Windows.Media.Imaging.BitmapCreateOptions]::PreservePixelFormat,
                [Windows.Media.Imaging.BitmapCacheOption]::OnLoad)
            $frame = $dec.Frames[0]
            $conv = [Windows.Media.Imaging.FormatConvertedBitmap]::new($frame,
                [Windows.Media.PixelFormats]::Bgra32, $null, 0)
            $stride = $conv.PixelWidth * 4
            $buf = [byte[]]::new($stride * $conv.PixelHeight)
            $conv.CopyPixels($buf, $stride, 0)
            $sha = [BitConverter]::ToString([Security.Cryptography.SHA256]::HashData($buf)).Replace('-', '').Substring(0, 16)
            "{0}`topened`t{1}x{2}`t{3}`t{4}`t{5}" -f $f, $frame.PixelWidth, $frame.PixelHeight, $frame.Format, $dec.CodecInfo.FriendlyName, $sha
        } finally { $stream.Dispose() }
    } catch {
        "{0}`tfailed`t{1}" -f $f, $_.Exception.Message.Split("`n")[0]
    }
}
