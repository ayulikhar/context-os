<#
  Smoke test for a running ContextOS API (Milestone 1: identity, scopes, tokens).

  Usage (backend must already be running):
      .\scripts\smoke.ps1                              # API at http://127.0.0.1:8000
      .\scripts\smoke.ps1 -Api http://127.0.0.1:8001   # another address (for example a token-mode server)

  What it does: creates two throwaway API tokens and one conversation titled "Smoke test (token)",
  then revokes the tokens. Token values are never printed. The conversation is left in your library
  so you can see it in the UI (cleanup SQL is in the walkthrough).
#>
param([string]$Api = "http://127.0.0.1:8000")

$script:pass = 0
$script:fail = 0

function Check([string]$Name, [bool]$Condition, [string]$Detail = "") {
  if ($Condition) { Write-Host "[PASS] $Name" -ForegroundColor Green; $script:pass++ }
  else { Write-Host "[FAIL] $Name  $Detail" -ForegroundColor Red; $script:fail++ }
}

# Returns Status (0 if the server could not be reached) and Json (parsed body, if any).
function Call([string]$Method, [string]$Path, [hashtable]$Headers = @{}, $Body = $null) {
  $params = @{ Method = $Method; Uri = "$Api$Path"; Headers = $Headers; UseBasicParsing = $true }
  if ($null -ne $Body) { $params.Body = ($Body | ConvertTo-Json -Depth 6); $params.ContentType = "application/json" }
  $status = 0
  $content = $null
  try {
    $r = Invoke-WebRequest @params
    $status = [int]$r.StatusCode
    $content = $r.Content
  } catch {
    $resp = $_.Exception.Response
    if ($null -ne $resp) { $status = [int]$resp.StatusCode }
  }
  $json = $null
  if ($content) { try { $json = $content | ConvertFrom-Json } catch { $json = $null } }
  return [pscustomobject]@{ Status = $status; Json = $json }
}

function Bearer([string]$Token) { return @{ Authorization = "Bearer $Token" } }

Write-Host "Smoke test against $Api" -ForegroundColor Cyan
Write-Host ""

# 1. Server and database
$health = Call GET "/health"
Check "API is reachable and the database answers" ($health.Status -eq 200 -and $health.Json.database -eq "ok") "(status $($health.Status))"
if ($health.Status -ne 200) {
  Write-Host ""
  Write-Host "Stop: the API is not answering. Start it with:  uvicorn app.main:app --reload --port 8000" -ForegroundColor Yellow
  exit 1
}

# 2. Which authentication mode is the server in?
$me = Call GET "/me"
if ($me.Status -eq 401) {
  Write-Host "Server is in AUTH_MODE=token (anonymous requests are refused). Running the token-mode checks only." -ForegroundColor Cyan
  Check "Anonymous /conversations is refused (401)" ((Call GET "/conversations").Status -eq 401)
  Check "Anonymous /me is refused (401)" ($me.Status -eq 401)
  Check "/health stays public (200)" ($health.Status -eq 200)
  Check "A made-up token is refused (401)" ((Call GET "/me" (Bearer "ctx_not_a_real_token")).Status -eq 401)
  Write-Host ""
  Write-Host "$($script:pass) passed, $($script:fail) failed"
  if ($script:fail -eq 0) { exit 0 } else { exit 1 }
}

Check "Anonymous request runs as the local user (AUTH_MODE=local)" ($me.Status -eq 200 -and $me.Json.actor -eq "user" -and $me.Json.authMode -eq "local") "(status $($me.Status))"
Check "The local user holds all three permissions" (($me.Json.scopes | Measure-Object).Count -eq 3)

# 3. A read-only token
$ro = Call POST "/tokens" @{} @{ name = "smoke read-only"; scopes = @("memory:read") }
Check "Create a read-only token (201)" ($ro.Status -eq 201 -and "$($ro.Json.token)".StartsWith("ctx_")) "(status $($ro.Status))"
if ($ro.Status -ne 201) { Write-Host "Stop: could not create a token." -ForegroundColor Yellow; exit 1 }
$roToken = $ro.Json.token
$roId = $ro.Json.id

$list = Call GET "/tokens"
Check "Token list shows the token but never its secret" (($list.Json | Where-Object { $_.id -eq $roId } | Measure-Object).Count -eq 1 -and -not ($list.Json[0].PSObject.Properties.Name -contains "token"))

$meTok = Call GET "/me" (Bearer $roToken)
Check "Token identifies itself as a token with only memory:read" ($meTok.Status -eq 200 -and $meTok.Json.actor -eq "token" -and ($meTok.Json.scopes -join ",") -eq "memory:read")
Check "Read-only token CAN read conversations (200)" ((Call GET "/conversations" (Bearer $roToken)).Status -eq 200)
Check "Read-only token CAN search (200)" ((Call GET "/search?q=smoke" (Bearer $roToken)).Status -eq 200)
Check "Read-only token can NOT write (403)" ((Call POST "/conversations" (Bearer $roToken) @{ title = "should be refused" }).Status -eq 403)
Check "Read-only token can NOT manage tokens (403)" ((Call GET "/tokens" (Bearer $roToken)).Status -eq 403)

# 4. A write token, used to store a conversation
$rw = Call POST "/tokens" @{} @{ name = "smoke read-write"; scopes = @("memory:read", "memory:write") }
Check "Create a read-write token (201)" ($rw.Status -eq 201) "(status $($rw.Status))"
$rwToken = $rw.Json.token
$rwId = $rw.Json.id
$conv = Call POST "/conversations" (Bearer $rwToken) @{
  title = "Smoke test (token)"; source = "manual"; tags = @("smoke")
  messages = @(
    @{ role = "user"; content = "hello from the smoke test" },
    @{ role = "assistant"; content = "reply from the smoke test" }
  )
}
Check "Read-write token CAN create a conversation (201)" ($conv.Status -eq 201 -and $conv.Json.messageCount -eq 2) "(status $($conv.Status))"
Check "Even a read-write token can NOT create tokens (403)" ((Call POST "/tokens" (Bearer $rwToken) @{ name = "child" }).Status -eq 403)

# 5. A token acts inside its owner's workspace, so the owner sees what it wrote
$mine = Call GET "/conversations"
Check "The owner sees the conversation the token wrote" (($mine.Json | Where-Object { $_.title -eq "Smoke test (token)" } | Measure-Object).Count -ge 1)
Check "Search finds it" ((Call GET "/search?q=smoke").Json | Measure-Object).Count -ge 1

# 6. Bad credentials never fall back to anonymous
Check "A made-up token is refused (401)" ((Call GET "/conversations" (Bearer "ctx_not_a_real_token")).Status -eq 401)
Check "A non-Bearer Authorization header is refused (401)" ((Call GET "/conversations" @{ Authorization = "Basic abc" }).Status -eq 401)

# 7. Revocation, then clean up
Check "Revoke the read-only token (204)" ((Call DELETE "/tokens/$roId").Status -eq 204)
Check "A revoked token stops working (401)" ((Call GET "/me" (Bearer $roToken)).Status -eq 401)
Check "Revoke the read-write token (204)" ((Call DELETE "/tokens/$rwId").Status -eq 204)
Check "The other revoked token also stops working (401)" ((Call GET "/me" (Bearer $rwToken)).Status -eq 401)

Write-Host ""
Write-Host "$($script:pass) passed, $($script:fail) failed" -ForegroundColor $(if ($script:fail -eq 0) { "Green" } else { "Red" })
if ($script:fail -eq 0) { exit 0 } else { exit 1 }
