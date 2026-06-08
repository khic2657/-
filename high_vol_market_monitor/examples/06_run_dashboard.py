"""Launch the interactive web dashboard.

Usage:
    python examples/06_run_dashboard.py [--port 5000] [--data path/to/data.parquet]

Opens http://localhost:5000 in the browser.
"""

import argparse
import os
import sys
import webbrowser
from pathlib import Path

# ── Bypass system proxy for localhost ──────────────────────────────
# Many dev machines run a local proxy (Clash, v2ray, etc.) that
# intercepts localhost and returns 502.  Setting NO_PROXY ensures
# the browser and Flask can talk directly.
os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")
os.environ.setdefault("no_proxy", "127.0.0.1,localhost")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from market_monitor.web.app import create_app


def main():
    parser = argparse.ArgumentParser(description="High-Vol Market Monitor Dashboard")
    parser.add_argument("--port", type=int, default=5000, help="Port number (default: 5000)")
    parser.add_argument("--host", type=str, default="127.0.0.1", help="Host (default: 127.0.0.1)")
    parser.add_argument("--data", type=str, default=None, help="Path to market data parquet")
    parser.add_argument("--debug", action="store_true", help="Enable Flask debug mode")
    parser.add_argument("--no-browser", action="store_true", help="Don't auto-open browser")
    args = parser.parse_args()

    data_path = Path(args.data) if args.data else None
    app = create_app(data_path=data_path)

    url = f"http://{args.host}:{args.port}"

    print("=" * 60)
    print("  High-Vol Asset Market Monitor — Dashboard")
    print("=" * 60)
    print(f"  URL:   {url}")
    print(f"  Data:  {data_path or 'auto-detect'}")
    print(f"  Debug: {args.debug}")
    print("=" * 60)

    # Warn about proxy
    proxy = os.environ.get("HTTP_PROXY") or os.environ.get("http_proxy")
    if proxy and "127.0.0.1" in proxy:
        print()
        print("  ⚠  检测到系统代理:", proxy)
        print("  ⚠  如果浏览器打不开，请在代理软件中将 127.0.0.1 加入直连/绕过列表")
        print("     或者在浏览器设置中关闭代理后重试")
        print()

    print("  Press Ctrl+C to stop.")
    print()

    # Auto-open browser (unless --no-browser or debug mode with reloader)
    if not args.no_browser and not args.debug:
        webbrowser.open(url)

    app.run(host=args.host, port=args.port, debug=args.debug, use_reloader=args.debug)


if __name__ == "__main__":
    main()
