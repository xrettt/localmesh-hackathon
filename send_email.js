#!/usr/bin/env node
/**
 * send_email.js — called by Python via subprocess to send a Gmail notification
 * Usage: node send_email.js '<json payload>'
 * Payload: { to, subject, body }
 */
const { ReplitConnectors } = require("@replit/connectors-sdk");

async function main() {
  const payload = JSON.parse(process.argv[2]);
  const { to, subject, body } = payload;

  const connectors = new ReplitConnectors();

  // Get sender address from profile
  const profileRes = await connectors.proxy(
    "google-mail",
    "/gmail/v1/users/me/profile"
  );
  if (!profileRes.ok) {
    console.error("Profile fetch failed:", profileRes.status);
    process.exit(1);
  }
  const { emailAddress: from } = await profileRes.json();

  // Build RFC 2822 message
  const raw = [
    `From: LocalMesh <${from}>`,
    `To: ${to}`,
    `Subject: ${subject}`,
    `MIME-Version: 1.0`,
    `Content-Type: text/html; charset=utf-8`,
    ``,
    body,
  ].join("\r\n");

  // Base64url encode
  const encoded = Buffer.from(raw)
    .toString("base64")
    .replace(/\+/g, "-")
    .replace(/\//g, "_")
    .replace(/=+$/, "");

  const sendRes = await connectors.proxy(
    "google-mail",
    "/gmail/v1/users/me/messages/send",
    { method: "POST", body: JSON.stringify({ raw: encoded }) }
  );

  if (!sendRes.ok) {
    const err = await sendRes.text();
    console.error("Send failed:", sendRes.status, err);
    process.exit(1);
  }

  const msg = await sendRes.json();
  console.log(JSON.stringify({ ok: true, messageId: msg.id, from }));
}

main().catch((e) => {
  console.error(e.message);
  process.exit(1);
});
