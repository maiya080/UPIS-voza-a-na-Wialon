@echo off
setlocal
set "FF_HTML_FOLDER=%~dp0"
set "FF_LAUNCH_FILE=%~f0"
powershell.exe -NoProfile -Command "$s=[IO.File]::ReadAllText($env:FF_LAUNCH_FILE); & ([ScriptBlock]::Create($s.Substring($s.LastIndexOf('# BEGIN LOCAL SERVER'))))"
if errorlevel 1 pause
exit /b
# BEGIN LOCAL SERVER
$ErrorActionPreference='Stop'
$file=Join-Path $env:FF_HTML_FOLDER 'Almaks_Dodela_vozaca.html'
if (!(Test-Path -LiteralPath $file)) { throw 'Raspakujte HTML i pokretac u isti folder.' }
$html=[IO.File]::ReadAllBytes($file)
Add-Type -AssemblyName System.Net.Http
[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12
$handler=[Net.Http.HttpClientHandler]::new()
$handler.AllowAutoRedirect=$false
$handler.UseCookies=$false
$http=[Net.Http.HttpClient]::new($handler)
$http.Timeout=[TimeSpan]::FromSeconds(25)
$http.MaxResponseContentBufferSize=33554432
$methods=@('token/login','core/logout','core/search_items','resource/get_driver_bindings','resource/bind_unit_driver')
$listener=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,0)
$listener.Start()
$port=$listener.LocalEndpoint.Port
$base="http://127.0.0.1:$port"
function Reply($stream,$code,$type,[byte[]]$body) {
    $lines=@("HTTP/1.1 $code","Content-Type: $type","Content-Length: $($body.Length)",'Cache-Control: no-store','X-Frame-Options: DENY','X-Content-Type-Options: nosniff','Connection: close','','')
    $head=[Text.Encoding]::ASCII.GetBytes(($lines -join ([char]13+[string][char]10)))
    $stream.Write($head,0,$head.Length)
    $stream.Write($body,0,$body.Length)
}
function Route($stream) {
    $reader=[IO.StreamReader]::new($stream,[Text.Encoding]::ASCII,$false,1024,$true)
    $first=$reader.ReadLine()
    $headers=@{}
    for ($i=0;$i -lt 80;$i++) {
        $line=$reader.ReadLine()
        if (!$line) { break }
        $k=$line.IndexOf(':')
        if ($line.Length -gt 8192 -or $k -lt 1) { return }
        $headers[$line.Substring(0,$k).ToLowerInvariant()]=$line.Substring($k+1).Trim()
    }
    if ($headers['host'] -ne "127.0.0.1:$port") { Reply $stream '403 Forbidden' 'text/plain' @(); return }
    if ($first -match '^GET /health HTTP/1[.][01]$') {
        Reply $stream '200 OK' 'text/plain' ([Text.Encoding]::ASCII.GetBytes('almaks-local-v2'))
        return
    }
    if ($first -match '^GET / HTTP/1[.][01]$') { Reply $stream '200 OK' 'text/html; charset=utf-8' $html; return }
    if ($first -notmatch '^POST /api HTTP/1[.][01]$' -or $headers['origin'] -ne $base -or $headers['x-almaks-app'] -ne 'dodele' -or $headers.ContainsKey('transfer-encoding')) {
        Reply $stream '403 Forbidden' 'text/plain' @(); return
    }
    [int]$length=0
    if (![int]::TryParse($headers['content-length'],[ref]$length) -or $length -lt 1 -or $length -gt 65536) { Reply $stream '400 Bad Request' 'text/plain' @(); return }
    $chars=[char[]]::new($length)
    if ($reader.ReadBlock($chars,0,$length) -ne $length) { return }
    $fields=@{}
    foreach ($pair in (-join $chars).Split('&')) {
        $equal=$pair.IndexOf('=')
        if ($equal -lt 1) { Reply $stream '400 Bad Request' 'text/plain' @(); return }
        $key=$pair.Substring(0,$equal)
        if ($key -cnotin @('svc','params','sid') -or $fields.ContainsKey($key)) { Reply $stream '400 Bad Request' 'text/plain' @(); return }
        $fields[$key]=[Net.WebUtility]::UrlDecode($pair.Substring($equal+1))
    }
    if ($fields['svc'] -cnotin $methods -or !$fields.ContainsKey('params')) { Reply $stream '400 Bad Request' 'text/plain' @(); return }
    $content=[Net.Http.StringContent]::new((-join $chars),[Text.Encoding]::UTF8,'application/x-www-form-urlencoded')
    $response=$null
    try {
        $response=$http.PostAsync('https://hst-api.wialon.com/wialon/ajax.html',$content).GetAwaiter().GetResult()
        if (!$response.IsSuccessStatusCode) { Reply $stream '502 Bad Gateway' 'text/plain' @(); return }
        $data=$response.Content.ReadAsByteArrayAsync().GetAwaiter().GetResult()
        Reply $stream '200 OK' 'application/json' $data
    } catch { Reply $stream '502 Bad Gateway' 'text/plain' @() }
    finally { $content.Dispose(); if ($null -ne $response) { $response.Dispose() } }
}
try {
    Write-Host "Almaks Dodela vozaca: $base/#local-api"
    Start-Process "$base/#local-api"
    while ($true) {
        $client=$listener.AcceptTcpClient()
        try {
            $client.ReceiveTimeout=3000
            $client.SendTimeout=5000
            Route $client.GetStream()
        } catch {
            $kind=$_.Exception.GetBaseException().GetType().Name
            Write-Host "Lokalna obrada zahteva: $kind"
            try { Reply $client.GetStream() '500 Internal Server Error' 'text/plain' @() } catch {}
        } finally { $client.Dispose() }
    }
} finally { $listener.Stop(); $http.Dispose() }
