param([ValidateSet(18088,18090)][int]$Port=18088)
$ErrorActionPreference='Stop'
$site='aintrix-phase2-workflow.localhost'
$frontend=if($Port -eq 18088){'aintrix-aurora-frontend'}else{'aintrix-aurora-verification'}
$private=Join-Path $env:LOCALAPPDATA 'AINTRIX/phase2'
$source=Get-Content (Join-Path $private 'workflow-nginx.conf') -Raw
if(-not $source.Contains('server_name '+$site) -or $source.Contains('server_name aintrix-phase2.localhost')){throw 'Disposable site configuration required'}
$candidate=$source.Replace('server backend:8000','server aintrix-aurora-backend:8000')
# Candidate assets come from its image, never the shared sites/assets symlink.
$candidate=$candidate.Replace('location /assets {','location /assets/aintrix_os/ { alias /home/frappe/frappe-bench/apps/aintrix_os/aintrix_os/public/; }'+[Environment]::NewLine+' location /assets {')
$config=Join-Path $private 'aurora-nginx.conf'
Set-Content $config $candidate
foreach($name in @($frontend,'aintrix-aurora-backend')) {
 if(docker ps -a --filter "name=^/$name`$" --format '{{.Names}}') { docker rm -f $name | Out-Null; if($LASTEXITCODE -ne 0){throw 'Could not replace candidate container'} }
}
if(-not (docker ps -a --filter 'name=^/aintrix-aurora-backend$' --format '{{.Names}}')) {
 docker run -d --name aintrix-aurora-backend --network aintrix-phase2_default --mount type=volume,source=aintrix-phase2_sites,target=/home/frappe/frappe-bench/sites --security-opt no-new-privileges:true aintrix-local/erpnext:aurora | Out-Null
 if($LASTEXITCODE -ne 0){throw 'Candidate backend failed'}
}
docker exec aintrix-aurora-backend bench --site $site clear-cache
if($LASTEXITCODE -ne 0){throw 'Candidate cache clear failed'}
# Only the disposable routing service is stopped.
if($Port -eq 18088 -and (docker ps --filter 'name=^/aintrix-phase2-workflow-routing$' --format '{{.Names}}')) { docker stop aintrix-phase2-workflow-routing | Out-Null }
docker run -d --rm --name $frontend --network aintrix-phase2_default --mount type=volume,source=aintrix-phase2_sites,target=/home/frappe/frappe-bench/sites,readonly --mount "type=bind,source=$config,target=/etc/nginx/conf.d/frappe.conf,readonly" --security-opt no-new-privileges:true -p "127.0.0.1:${Port}:8080" --entrypoint nginx aintrix-local/erpnext:aurora -g 'daemon off;' | Out-Null
if($LASTEXITCODE -ne 0){throw 'Candidate frontend failed'}
docker exec $frontend nginx -t
