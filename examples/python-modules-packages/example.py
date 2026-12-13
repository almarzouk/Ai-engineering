from pathlib import Path
import subprocess
import sys

from invoice_tools.totals import total_cents

if __name__ == "__main__":
    assert total_cents([50, 20]) == 70
    output = subprocess.check_output(
        [sys.executable, "-m", "invoice_tools", "125", "375"],
        cwd=Path(__file__).parent, text=True,
    )
    assert output.strip() == "500"
    print(output.strip())
