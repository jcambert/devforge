#Requires -Version 7.2
BeforeAll { $projectRoot = Split-Path -Parent $PSScriptRoot }
Describe 'PowerShell syntax' {
    It 'parses every PowerShell script' {
        $files = @(Get-ChildItem -LiteralPath $projectRoot -Filter '*.ps1' -File -Recurse)
        $files.Count | Should -BeGreaterThan 0
        foreach ($file in $files) {
            $tokens = $null; $parseErrors = $null
            [void][System.Management.Automation.Language.Parser]::ParseFile($file.FullName, [ref]$tokens, [ref]$parseErrors)
            if ($parseErrors) { throw "Syntax error in $($file.FullName): $($parseErrors | Out-String)" }
        }
    }
}
Describe 'PowerShell CLI regression' {
    It 'passes isolated initialization and module checks' {
        & (Join-Path $projectRoot 'tests/Test-DevForge.ps1')
        $? | Should -BeTrue
    }
}
