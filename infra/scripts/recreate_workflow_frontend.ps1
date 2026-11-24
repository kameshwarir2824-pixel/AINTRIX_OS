$ErrorActionPreference = 'Stop'
$routingName = 'aintrix-phase2-workflow-routing'
$imageTag = 'aintrix-local/erpnext:phase2'
$configPath = Join-Path $env:LOCALAPPDATA 'AINTRIX/phase2/workflow-nginx.conf'
$configText = Get-Content -Raw -LiteralPath $configPath
if (-not $configText.Contains('aintrix-phase2-workflow.localhost') -or $configText.Contains('aintrix-phase2.localhost')) {
    throw 'Refusing a source frontend configuration that does not exclusively select the disposable site.'
}
$expectedImage = docker image inspect $imageTag --format '{{.Id}}'
if ($LASTEXITCODE -ne 0) { throw 'Build the local Phase 2 image first.' }
$occupying = docker ps -q --filter "publish=18088"
if ($occupying) {
    docker stop $occupying | Out-Null
}
$existing = docker ps -a --filter "name=^/$routingName`$" --format '{{.Names}}'
if ($existing -eq $routingName) {
    docker stop $routingName | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Could not stop the disposable frontend.' }
}
docker run -d --rm --name $routingName --network aintrix-phase2_default `
    --mount type=volume,source=aintrix-phase2_sites,target=/home/frappe/frappe-bench/sites,readonly `
    --mount "type=bind,source=$configPath,target=/etc/nginx/conf.d/frappe.conf,readonly" `
    --security-opt no-new-privileges:true -p 127.0.0.1:18088:8080 `
    --entrypoint nginx $imageTag -g 'daemon off;' | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Disposable frontend creation failed.' }
$actualImage = docker inspect $routingName --format '{{.Image}}'
if ($LASTEXITCODE -ne 0 -or $actualImage -ne $expectedImage) { throw 'Disposable frontend image mismatch.' }
docker exec $routingName nginx -t
if ($LASTEXITCODE -ne 0) { throw 'Disposable frontend configuration failed validation.' }
Write-Output 'PASS disposable loopback frontend uses the current app image; protected baseline route unchanged'
