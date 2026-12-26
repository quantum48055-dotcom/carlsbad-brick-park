# Serves the web folder at http://localhost:<port>/ and opens it in the default browser. Used by start-windows.bat.
# Needs only the Windows PowerShell that ships with Windows 10 and 11: no installs, no administrator rights. WebGPU works on
# localhost but not on pages opened straight from a folder, which is why there is a server at all.
#   start-windows.bat -Port 9000 -NoBrowser
param([int]$Port = 8080, [string]$Page = '', [switch]$NoBrowser)
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath([IO.Path]::Combine($PSScriptRoot, '..', 'web'))
$types = @{
  '.html' = 'text/html; charset=utf-8'; '.js' = 'text/javascript; charset=utf-8'; '.json' = 'application/json'; '.css' = 'text/css'
  '.glb' = 'model/gltf-binary'; '.bin' = 'application/octet-stream'; '.png' = 'image/png'; '.jpg' = 'image/jpeg'
  '.webp' = 'image/webp'; '.svg' = 'image/svg+xml'; '.ico' = 'image/x-icon'
}

# The first free port from the wanted one on.
$listener = $null
foreach ($p in $Port..($Port + 20)) {
  $try = New-Object System.Net.HttpListener
  $try.Prefixes.Add("http://localhost:$p/")
  try { $try.Start(); $listener = $try; $Port = $p; break } catch { $try.Close() }
}
if ($null -eq $listener) { Write-Host 'No free port found. Try: start-windows.bat -Port 9000'; exit 1 }

$url = "http://localhost:$Port/$Page"
Write-Host ''
Write-Host "  Brick Park 3D is running at $url"
Write-Host '  Best in Chrome or Edge (113 or newer) or Firefox (141 or newer).'
Write-Host '  Close this window to stop.'
Write-Host ''
if (-not $NoBrowser) { Start-Process $url }

while ($listener.IsListening) {
  $context = $listener.GetContext()
  $response = $context.Response
  try {
    $name = [Uri]::UnescapeDataString($context.Request.Url.AbsolutePath).TrimStart('/')
    if ($name -eq '' -or $name.EndsWith('/')) { $name += 'index.html' }
    $file = [IO.Path]::GetFullPath([IO.Path]::Combine($root, $name))
    $inside = $file.StartsWith($root + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)
    $response.Headers.Add('Cache-Control', 'no-cache')
    if ($context.Request.HttpMethod -notin 'GET', 'HEAD') { $response.StatusCode = 405 }
    elseif (-not $inside -or -not [IO.File]::Exists($file)) { $response.StatusCode = 404 }
    else {
      $type = $types[[IO.Path]::GetExtension($file).ToLowerInvariant()]
      if (-not $type) { $type = 'application/octet-stream' }
      $response.ContentType = $type
      $bytes = [IO.File]::ReadAllBytes($file)
      $response.ContentLength64 = $bytes.Length
      if ($context.Request.HttpMethod -eq 'GET') { $response.OutputStream.Write($bytes, 0, $bytes.Length) }
    }
  } catch { Write-Host "  $($_.Exception.Message)" }       # a closed tab in the middle of a file is no reason to stop
  finally { try { $response.Close() } catch { } }
}
