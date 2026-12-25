# Lysley waitlist on Supabase: setup (no domain needed)

Sign-ups work like this:
1. A visitor fills in name, gender, email and what they do.
2. They prove the email is theirs in one of two ways:
   - **Email code:** they get a 6-digit code from Lysley's Gmail address and type it in.
   - **Continue with Google** (optional): Google confirms the email. No code, no email sent, no daily limit.
3. Nothing is saved until the email is verified, so made-up emails never get on the list.
4. Each email can only be on the list once. Signing up again with the same email just shows their existing ticket.

Everything below is free and needs no domain. It takes about 20 minutes.

## 1. Create the project
- Go to https://supabase.com, sign up, and click **New project** (Free plan).
- Pick a region close to most of your users.
- Save the database password in your password manager.

## 2. Create the table
- Open **SQL Editor → New query**.
- Paste all of `supabase/schema.sql` and click **Run**.
- You should see "Success. No rows returned".

## 3. Turn on email codes
> Supabase locks the email templates until a custom sender is connected. **Do step 4 (Gmail sender) first**, then come back for the templates below.

**Authentication → Sign In / Providers → Email**
- Email provider: **on**.
- Confirm email: **on**.
- Email OTP length: **6**.
- Email OTP expiration: **600** seconds.

**Authentication → Emails → Templates**
Edit both **Confirm signup** and **Magic Link**:
- Subject: `Your Lysley code: {{ .Token }}`
- Body:
  ```html
  <img src="https://lysley.vercel.app/brand/email-logo.png" width="180" alt="Lysley" style="display:block;margin:0 0 20px">
  <h2>Your Lysley code</h2>
  <p>Enter this code to claim your ticket to Lysley's first wave:</p>
  <p style="font-size:28px;letter-spacing:6px;font-weight:bold">{{ .Token }}</p>
  <p>It expires in 10 minutes. If you didn't ask for it, you can ignore this email.</p>
  ```

**Authentication → URL Configuration**
- Site URL: `https://lysley.vercel.app`
- Redirect URLs: add `https://lysley.vercel.app/**`

## 4. Send the codes from Gmail (free, no domain)
This replaces Supabase's own sender, which only reaches your Supabase team (2 emails an hour).
A free Gmail account sends about **500 emails a day**. That's plenty for a waitlist, and Google sign-in (step 5) has no limit at all.

1. Create a Gmail account just for Lysley, for example `lysley.team@gmail.com`.
2. In that account, open **Google Account → Security** and turn on **2-Step Verification**.
3. Still in Security, open **App passwords**, create one called `Supabase`, and copy the 16-character password.
4. In Supabase go to **Authentication → Emails → SMTP Settings** and turn on custom SMTP:
   - Host: `smtp.gmail.com`
   - Port: `465`
   - Username: the full Gmail address
   - Password: the 16-character app password
   - Sender email: the same Gmail address
   - Sender name: `Lysley`
5. In **Authentication → Rate Limits**, set "emails sent per hour" to **20**. That keeps you under Gmail's daily limit.

## 5. Optional: Continue with Google (unlimited, free)
1. Open https://console.cloud.google.com, create a project called `Lysley`, then go to **APIs & Services**.
2. Set up the **OAuth consent screen**:
   - Type: External.
   - App name: Lysley. Add your support email.
   - Add only the `email`, `profile` and `openid` scopes. These need no Google review.
   - Publish the app.
3. Go to **Credentials → Create credentials → OAuth client ID → Web application**:
   - Authorized JavaScript origins: `https://lysley.vercel.app`
   - Authorized redirect URI: `https://YOUR-PROJECT-REF.supabase.co/auth/v1/callback`. The exact URL is shown in Supabase under **Authentication → Sign In / Providers → Google**.
4. Copy the Client ID and Client secret into that Google provider page in Supabase, and turn it on.

## 6. Send Claude the public values
From **Project Settings → API Keys**:
- **Project URL** (`https://abcdefgh.supabase.co`)
- **Publishable key** (`sb_publishable_…`), or the legacy **anon public** key
- Whether you did step 5 (Google sign-in)

Both values are meant to be public. **Never share the `service_role`/secret key, the Gmail app password, or the Google client secret.**

## 7. See who signed up
Go to **Table Editor → waitlist**. You can export it to CSV from there.
