"""
send_email.py — thin Python wrapper around send_email.js
Calls the Node.js script via subprocess so the Streamlit app can send
Gmail notifications without needing the replit-connectors pip package.
"""
import json
import subprocess
from pathlib import Path

_SCRIPT = Path(__file__).parent / "send_email.js"


def _html_body(ticket: dict, company: str) -> str:
    return f"""
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <style>
    body {{ font-family: 'Segoe UI', Arial, sans-serif; background: #f5f3ff;
            margin: 0; padding: 32px; color: #1a202c; }}
    .card {{ background: #fff; border-radius: 16px; padding: 32px 36px;
             max-width: 520px; margin: 0 auto;
             box-shadow: 0 4px 24px rgba(79,70,229,0.10); }}
    .logo {{ font-size: 1.5rem; font-weight: 800; color: #4f46e5;
             margin-bottom: 4px; }}
    .badge {{ display: inline-block; background: #ede9fe; color: #4f46e5;
              font-size: 0.72rem; font-weight: 700; padding: 3px 10px;
              border-radius: 999px; margin-bottom: 20px; }}
    .ticket {{ font-size: 1.6rem; font-weight: 800; color: #4f46e5;
               letter-spacing: -0.02em; margin-bottom: 20px; }}
    .divider {{ border: none; border-top: 2px dashed #ddd6fe; margin: 16px 0; }}
    .row {{ display: flex; justify-content: space-between;
            font-size: 0.88rem; padding: 6px 0; }}
    .label {{ color: #718096; font-weight: 500; }}
    .value {{ font-weight: 700; color: #1a202c; }}
    .status {{ background: #fef9c3; color: #92400e; font-size: 0.78rem;
               font-weight: 700; padding: 6px 14px; border-radius: 999px;
               display: inline-block; margin-top: 20px; }}
    .footer {{ font-size: 0.75rem; color: #a0aec0; margin-top: 24px; }}
  </style>
</head>
<body>
  <div class="card">
    <div class="logo">🛍️ LocalMesh</div>
    <div class="badge">Transfer Request</div>
    <div class="ticket">{ticket['id']}</div>
    <hr class="divider">
    <div class="row"><span class="label">Item</span>
                     <span class="value">{ticket['item']}</span></div>
    <div class="row"><span class="label">Quantity</span>
                     <span class="value">{ticket['qty']} units</span></div>
    <div class="row"><span class="label">Requested by</span>
                     <span class="value">{company} ({ticket['to_store']})</span></div>
    <div class="row"><span class="label">To be sent from</span>
                     <span class="value">{ticket['from_store']}</span></div>
    <div class="row"><span class="label">Issued</span>
                     <span class="value">{ticket['issued']}</span></div>
    <hr class="divider">
    <div class="status">⏳ Pending Courier Pickup</div>
    <div class="footer">
      This is an automated transfer request from the LocalMesh Retail Rebalancer.
      Please prepare the items listed above for courier pickup.
    </div>
  </div>
</body>
</html>
"""


def _cancellation_html_body(ticket: dict, company: str) -> str:
    return f"""
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <style>
    body {{ font-family: 'Segoe UI', Arial, sans-serif; background: #f5f3ff;
            margin: 0; padding: 32px; color: #1a202c; }}
    .card {{ background: #fff; border-radius: 16px; padding: 32px 36px;
             max-width: 520px; margin: 0 auto;
             box-shadow: 0 4px 24px rgba(79,70,229,0.10); }}
    .logo {{ font-size: 1.5rem; font-weight: 800; color: #4f46e5; margin-bottom: 4px; }}
    .badge {{ display: inline-block; background: #fee2e2; color: #b91c1c;
              font-size: 0.72rem; font-weight: 700; padding: 3px 10px;
              border-radius: 999px; margin-bottom: 20px; }}
    .ticket {{ font-size: 1.6rem; font-weight: 800; color: #4f46e5;
               letter-spacing: -0.02em; margin-bottom: 20px; }}
    .divider {{ border: none; border-top: 2px dashed #ddd6fe; margin: 16px 0; }}
    .row {{ display: flex; justify-content: space-between;
            font-size: 0.88rem; padding: 6px 0; }}
    .label {{ color: #718096; font-weight: 500; }}
    .value {{ font-weight: 700; color: #1a202c; }}
    .status {{ background: #fee2e2; color: #b91c1c; font-size: 0.78rem;
               font-weight: 700; padding: 6px 14px; border-radius: 999px;
               display: inline-block; margin-top: 20px; }}
    .footer {{ font-size: 0.75rem; color: #a0aec0; margin-top: 24px; }}
  </style>
</head>
<body>
  <div class="card">
    <div class="logo">🛍️ LocalMesh</div>
    <div class="badge">❌ Request Cancelled</div>
    <div class="ticket">{ticket['ticket_id']}</div>
    <hr class="divider">
    <div class="row"><span class="label">Item</span>
                     <span class="value">{ticket['item']}</span></div>
    <div class="row"><span class="label">Quantity</span>
                     <span class="value">{ticket['qty']} units</span></div>
    <div class="row"><span class="label">Requested by</span>
                     <span class="value">{company} ({ticket['to_store']})</span></div>
    <div class="row"><span class="label">Was to be sent from</span>
                     <span class="value">{ticket['from_store']}</span></div>
    <div class="row"><span class="label">Originally issued</span>
                     <span class="value">{ticket['issued']}</span></div>
    <hr class="divider">
    <div class="status">❌ Cancelled</div>
    <div class="footer">
      This transfer request has been cancelled by {company}.
      No further action is required.
    </div>
  </div>
</body>
</html>
"""


def send_cancellation_email(ticket: dict, to_email: str, company: str) -> dict:
    """Send a cancellation confirmation email for a transfer request."""
    payload = {
        "to": to_email,
        "subject": f"[LocalMesh] Cancelled: Transfer Request {ticket['ticket_id']} — {ticket['item']}",
        "body": _cancellation_html_body(ticket, company),
    }
    try:
        result = subprocess.run(
            ["node", str(_SCRIPT), json.dumps(payload)],
            capture_output=True, text=True, timeout=20,
        )
        if result.returncode != 0:
            return {"ok": False, "error": result.stderr.strip() or "Unknown error"}
        return json.loads(result.stdout.strip())
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "Email send timed out."}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def send_transfer_notification(ticket: dict, to_email: str, company: str) -> dict:
    """
    Send a transfer request notification email.
    Returns {'ok': True, 'messageId': '...', 'from': '...'} on success,
    or {'ok': False, 'error': '...'} on failure.
    """
    payload = {
        "to": to_email,
        "subject": f"[LocalMesh] Transfer Request {ticket['id']} — {ticket['item']}",
        "body": _html_body(ticket, company),
    }
    try:
        result = subprocess.run(
            ["node", str(_SCRIPT), json.dumps(payload)],
            capture_output=True,
            text=True,
            timeout=20,
        )
        if result.returncode != 0:
            return {"ok": False, "error": result.stderr.strip() or "Unknown error"}
        return json.loads(result.stdout.strip())
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "Email send timed out."}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
