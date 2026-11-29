param(
    [ValidateSet('approach','leave','name','sound','touch-head','touch-tail','face-left','face-center','face-right')]
    [string]$Event = 'approach',
    [string]$HostName = '127.0.0.1',
    [int]$Port = 27844
)

$packets = switch ($Event) {
    'approach' {
        @(
            '{"type":"tof","distance":0.72}',
            '{"type":"face","detected":true,"x":0.0,"y":0.0,"confidence":0.96}'
        )
    }
    'leave'       { @('{"type":"leave"}') }
    'name'        { @('{"type":"speech","transcript":"皮蛋，过来","level":0.55}') }
    'sound'       { @('{"type":"microphone","level":0.92,"nameDetected":false,"confidence":0.90}') }
    'touch-head'  { @('{"type":"touch","zone":"head","strength":0.92}') }
    'touch-tail'  { @('{"type":"touch","zone":"tail","strength":0.82}') }
    'face-left'   { @('{"type":"face","detected":true,"x":-0.70,"y":0.0,"confidence":0.95}') }
    'face-center' { @('{"type":"face","detected":true,"x":0.0,"y":0.0,"confidence":0.95}') }
    'face-right'  { @('{"type":"face","detected":true,"x":0.70,"y":0.0,"confidence":0.95}') }
}

$client = [System.Net.Sockets.UdpClient]::new()
try {
    foreach ($packet in $packets) {
        $bytes = [System.Text.Encoding]::UTF8.GetBytes($packet)
        [void]$client.Send($bytes, $bytes.Length, $HostName, $Port)
        Write-Host "Sent $Event to ${HostName}:$Port -> $packet"
        Start-Sleep -Milliseconds 80
    }
}
finally {
    $client.Dispose()
}
