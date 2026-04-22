import os
import streamlit as st
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


def send_enquiry_email(name, email, subject, message):
    sender_email = "xxxxxxxxxxxxxxxxx@example.com"
    sender_password = os.environ.get("EMAIL_PASSWORD", "")

    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = sender_email
    msg['Reply-To'] = email
    msg['Subject'] = f"[Client Enquiry] {subject} — from {name}"

    body = f"""New enquiry received via the Client-Counselor Matching System.

Name    : {name}
Email   : {email}
Subject : {subject}

Message:
{message}

---
Reply directly to this email to respond to {name}.
"""
    msg.attach(MIMEText(body, 'plain'))

    server = smtplib.SMTP('smtp.gmail.com', 587)
    server.starttls()
    server.login(sender_email, sender_password)
    server.sendmail(sender_email, sender_email, msg.as_string())
    server.quit()


def show_contactus_page():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=DM+Sans:wght@300;400;500;600&display=swap');

        /* ── Hero ─────────────────────────────────────────────────────── */
        .cu-hero {
            position: relative;
            overflow: hidden;
            background-color: #FAFAFF;
            background-image:
                radial-gradient(at 0% 0%, #E9DFFF 0px, transparent 60%),
                radial-gradient(at 100% 100%, #F0E6FF 0px, transparent 60%);
            border-radius: 20px;
            padding: 48px 52px;
            margin-bottom: 32px;
            border: 1px solid rgba(124,58,237,0.15);
            box-shadow: 0 16px 32px -8px rgba(124,58,237,0.12), inset 0 1px 0 rgba(255,255,255,0.9);
        }
        .cu-eyebrow {
            color: #8B5CF6;
            font-size: 11px;
            font-weight: 600;
            letter-spacing: 0.12em;
            text-transform: uppercase;
            background: rgba(167,139,250,0.12);
            border: 1px solid rgba(167,139,250,0.25);
            border-radius: 20px;
            padding: 4px 14px;
            margin-bottom: 20px;
            display: inline-block;
        }
        .cu-hero-title {
            font-family: 'DM Serif Display', serif;
            font-size: 42px;
            color: #1A1A2E;
            margin-bottom: 16px;
            line-height: 1.15;
            letter-spacing: -0.5px;
        }
        .cu-hero-copy {
            font-size: 16px;
            color: #4A4A5C;
            margin: 0;
            line-height: 1.65;
            max-width: 520px;
        }
        .cu-hero-emoji {
            font-size: 90px;
            line-height: 1;
            position: absolute;
            right: 48px;
            bottom: -10px;
            opacity: 0.18;
            transform: rotate(-8deg);
            pointer-events: none;
        }

        /* ── Info cards ───────────────────────────────────────────────── */
        .cu-info-card {
            background: #FFFFFF;
            border-radius: 16px;
            padding: 28px;
            border: 1px solid rgba(0,0,0,0.06);
            box-shadow: 0 2px 8px rgba(0,0,0,0.04);
            height: 100%;
            transition: box-shadow 0.2s ease, border-color 0.2s ease, transform 0.2s ease;
        }
        .cu-info-card:hover {
            box-shadow: 0 8px 24px rgba(124,58,237,0.1);
            border-color: rgba(139,92,246,0.3);
            transform: translateY(-2px);
        }
        .cu-info-icon {
            font-size: 28px;
            margin-bottom: 12px;
            line-height: 1;
        }
        .cu-info-label {
            font-size: 11px;
            font-weight: 600;
            letter-spacing: 0.1em;
            text-transform: uppercase;
            color: #8B5CF6;
            margin-bottom: 6px;
        }
        .cu-info-value {
            font-size: 15px;
            font-weight: 600;
            color: #1A1A2E;
            margin-bottom: 4px;
        }
        .cu-info-sub {
            font-size: 13px;
            color: #8B8B9A;
            margin: 0;
            line-height: 1.5;
        }

        /* ── Form card ────────────────────────────────────────────────── */
        .cu-form-card {
            background: #FFFFFF;
            border-radius: 20px;
            padding: 36px 40px;
            border: 1px solid rgba(0,0,0,0.06);
            box-shadow: 0 2px 10px rgba(0,0,0,0.04);
            margin-top: 8px;
        }
        .cu-form-title {
            font-family: 'DM Serif Display', serif;
            font-size: 24px;
            color: #1A1A2E;
            margin-bottom: 6px;
        }
        .cu-form-sub {
            font-size: 14px;
            color: #8B8B9A;
            margin-bottom: 24px;
            line-height: 1.6;
        }

        /* ── Hours card ───────────────────────────────────────────────── */
        .cu-hours-card {
            background: linear-gradient(135deg, #1A1A2E 0%, #2D1B6E 100%);
            border-radius: 20px;
            padding: 32px 36px;
            margin-top: 8px;
            position: relative;
            overflow: hidden;
        }
        .cu-hours-card::before {
            content: '';
            position: absolute;
            top: -40px; right: -40px;
            width: 180px; height: 180px;
            background: radial-gradient(circle, rgba(139,92,246,0.25) 0%, transparent 70%);
            pointer-events: none;
        }
        .cu-hours-title {
            font-family: 'DM Serif Display', serif;
            font-size: 20px;
            color: #FFFFFF;
            margin-bottom: 20px;
        }
        .cu-hours-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 10px 0;
            border-bottom: 1px solid rgba(255,255,255,0.08);
        }
        .cu-hours-row:last-child {
            border-bottom: none;
        }
        .cu-hours-day {
            font-size: 14px;
            color: rgba(255,255,255,0.7);
        }
        .cu-hours-time {
            font-size: 14px;
            font-weight: 600;
            color: #FFFFFF;
        }
        .cu-hours-closed {
            font-size: 14px;
            font-weight: 600;
            color: rgba(239,68,68,0.8);
        }

        /* ── Divider ──────────────────────────────────────────────────── */
        .cu-divider {
            border: none;
            border-top: 1px solid rgba(0,0,0,0.08);
            margin: 32px 0;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    # ── Hero ──────────────────────────────────────────────────────────────────
    st.markdown(
        """
        <div class="cu-hero">
            <div style="position: relative; z-index: 2;">
                <div class="cu-eyebrow">Contact Us</div>
                <div class="cu-hero-title">We're here to help.</div>
                <p class="cu-hero-copy">Have a question or need support? Reach out to our team and we'll get back to you as soon as possible.</p>
            </div>
            <div class="cu-hero-emoji">📬</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── Contact info cards ────────────────────────────────────────────────────
    c1, c2, c3 = st.columns(3, gap="medium")

    with c1:
        st.markdown(
            """
            <div class="cu-info-card">
                <div class="cu-info-icon">📧</div>
                <div class="cu-info-label">Email</div>
                <div class="cu-info-value">xxxxxxxxxxxxxxxxx@example.com</div>
                <p class="cu-info-sub">We reply within 24–48 hours on business days.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with c2:
        st.markdown(
            """
            <div class="cu-info-card">
                <div class="cu-info-icon">📞</div>
                <div class="cu-info-label">Phone</div>
                <div class="cu-info-value">+60 12-345 6789</div>
                <p class="cu-info-sub">Available Mon – Fri, 9 AM to 5 PM.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with c3:
        st.markdown(
            """
            <div class="cu-info-card">
                <div class="cu-info-icon">📍</div>
                <div class="cu-info-label">Location</div>
                <div class="cu-info-value">Kuala Lumpur, Malaysia</div>
                <p class="cu-info-sub">In-person sessions available by appointment.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown('<hr class="cu-divider">', unsafe_allow_html=True)

    # ── Form + Hours ──────────────────────────────────────────────────────────
    form_col, hours_col = st.columns([3, 2], gap="large")

    with form_col:
        st.markdown(
            """
            <div class="cu-form-card">
                <div class="cu-form-title">Send us a message</div>
                <p class="cu-form-sub">Fill in the form below and our coordinator will get back to you.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("<div style='height: 8px'></div>", unsafe_allow_html=True)

        with st.form("contact_form", clear_on_submit=True):
            name = st.text_input("Your name", placeholder="e.g. Ahmad Faiz")
            email = st.text_input("Your email", placeholder="e.g. ahmad@email.com")
            subject = st.selectbox(
                "Subject",
                ["General Enquiry", "Help with Matching", "Request Follow-up", "Technical Issue", "Other"],
            )
            message = st.text_area("Message", placeholder="Tell us how we can help you...", height=140)
            submitted = st.form_submit_button("Send Message", use_container_width=True, type="primary")

        if submitted:
            if not name.strip() or not email.strip() or not message.strip():
                st.error("Please fill in your name, email, and message before sending.")
            elif "@" not in email or "." not in email:
                st.error("Please enter a valid email address.")
            else:
                try:
                    send_enquiry_email(name.strip(), email.strip(), subject, message.strip())
                    st.success(f"Thank you, {name.strip()}! Your message has been sent. We'll get back to you within 24–48 hours.")
                except Exception:
                    st.error("Failed to send your message. Please try again or email us directly.")

    with hours_col:
        st.markdown(
            """
            <div class="cu-hours-card">
                <div class="cu-hours-title">Office Hours</div>
                <div class="cu-hours-row">
                    <span class="cu-hours-day">Monday</span>
                    <span class="cu-hours-time">9:00 AM – 5:00 PM</span>
                </div>
                <div class="cu-hours-row">
                    <span class="cu-hours-day">Tuesday</span>
                    <span class="cu-hours-time">9:00 AM – 5:00 PM</span>
                </div>
                <div class="cu-hours-row">
                    <span class="cu-hours-day">Wednesday</span>
                    <span class="cu-hours-time">9:00 AM – 5:00 PM</span>
                </div>
                <div class="cu-hours-row">
                    <span class="cu-hours-day">Thursday</span>
                    <span class="cu-hours-time">9:00 AM – 5:00 PM</span>
                </div>
                <div class="cu-hours-row">
                    <span class="cu-hours-day">Friday</span>
                    <span class="cu-hours-time">9:00 AM – 5:00 PM</span>
                </div>
                <div class="cu-hours-row">
                    <span class="cu-hours-day">Saturday</span>
                    <span class="cu-hours-closed">Closed</span>
                </div>
                <div class="cu-hours-row">
                    <span class="cu-hours-day">Sunday</span>
                    <span class="cu-hours-closed">Closed</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
