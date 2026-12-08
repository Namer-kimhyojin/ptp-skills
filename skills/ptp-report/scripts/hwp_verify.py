"""(선택) 설치된 한글로 HWPX를 열어 실제 쪽수를 세고 PDF로 저장한다. Windows + 한글 설치 PC 전용.

  python hwp_verify.py 보고서.hwpx            → 쪽수 출력, 보고서.hwp.pdf 저장
  python hwp_verify.py 보고서.hwpx --png      → PDF 쪽별 PNG도 저장(PyMuPDF 필요)

한글이 없으면 아무것도 하지 않고 알린다(생성에는 필요 없음). 미리보기보다 정확하므로 한글이 있으면 이것으로 쪽수를 확인한다.
"""
import subprocess
import sys
from pathlib import Path

PS = r'''
$ErrorActionPreference = 'Stop'
try { $h = New-Object -ComObject 'HWPFrame.HwpObject' } catch { Write-Output 'NOHWP'; exit 0 }
try { $null = $h.RegisterModule('FilePathCheckDLL', 'FilePathCheckerModule') } catch {}
try { $h.XHwpWindows.Item(0).Visible = $false } catch {}
$ok = $h.Open('__SRC__', 'HWPX', 'forceopen:true')
if (-not $ok) { Write-Output 'OPENFAIL'; $h.Quit(); exit 0 }
Write-Output ('PAGES=' + $h.PageCount)
$null = $h.SaveAs('__PDF__', 'PDF', '')
$h.Clear(1); $h.Quit()
'''


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    if sys.platform != 'win32':
        print('한글 확인 생략: Windows가 아님')
        return
    src = Path(sys.argv[1]).resolve()
    pdf = src.with_suffix('.hwp.pdf')
    script = PS.replace('__SRC__', str(src).replace("'", "''")).replace('__PDF__', str(pdf).replace("'", "''"))
    r = subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command', script],
                       capture_output=True, text=True, timeout=180)
    out = (r.stdout or '') + (r.stderr or '')
    if 'NOHWP' in out:
        print('한글 확인 생략: 한글(HWPFrame.HwpObject)이 설치되어 있지 않음')
        return
    if 'OPENFAIL' in out or 'PAGES=' not in out:
        print('한글에서 열지 못함:', out.strip()[:500])
        sys.exit(1)
    pages = int(out.split('PAGES=')[1].split()[0])
    print('한글 쪽수:', pages, '| PDF:', pdf)
    if '--png' in sys.argv:
        import pymupdf
        doc = pymupdf.open(pdf)
        for i, page in enumerate(doc, 1):
            png = src.with_name('%s.hwp-%d.png' % (src.stem, i))
            page.get_pixmap(dpi=80).save(png)
            print('PNG:', png)


if __name__ == '__main__':
    main()
