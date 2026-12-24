@echo off
REM Create junctions so Claude Code finds the shared skills.
REM Run once from the project root.
if not exist ".claude\skills" mkdir ".claude\skills"
for %%D in (run-tests build-exe add-ui-card) do (
    if not exist ".claude\skills\%%D" (
        mklink /J ".claude\skills\%%D" ".agents\skills\%%D"
    )
)
echo Done.
