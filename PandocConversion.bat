@echo off
setlocal DisableDelayedExpansion
chcp 65001 > nul

:: Converts one or more Markdown files (.md) to landscape PDF files.
:: Usage: drag and drop the file(s) onto this script, or run
::        PandocConversion.bat "file1.md" ["file2.md" ...]
:: Each PDF is saved next to its Markdown file.
:: Requires pandoc and a LaTeX distribution (e.g. MiKTeX).

if "%~1"=="" (
    echo Usage: drag and drop one or more .md files onto this script, or run
    echo        PandocConversion.bat "file1.md" ["file2.md" ...]
    echo.
    pause
    exit /b 1
)

where pandoc > nul 2>&1
if errorlevel 1 (
    echo Error: pandoc was not found. See https://pandoc.org/installing.html
    echo.
    pause
    exit /b 1
)

set "FAILED=0"

:next
if "%~1"=="" goto done

echo Converting "%~nx1" to a landscape PDF...

:: Work in the folder of the input file
pushd "%~dp1"
pandoc "%~nx1" -o "%~n1.pdf" -V "geometry:landscape,margin=1in"
if errorlevel 1 (
    echo Error: conversion of "%~nx1" failed.
    set "FAILED=1"
) else (
    echo Output file: "%~dpn1.pdf"
)
popd
echo.
shift
goto next

:done
if "%FAILED%"=="0" (echo Conversion complete.) else (echo Finished with errors.)
echo.
pause
exit /b %FAILED%
