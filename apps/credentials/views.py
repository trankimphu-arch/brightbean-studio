from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from apps.credentials.models import PlatformCredential
from apps.members.decorators import require_org_role


@login_required
@require_org_role("admin")
def credentials_list(request):
    org = getattr(request, "org", None)
    if not org:
        messages.error(request, "No organization context found.")
        return redirect("dashboard")

    fb_cred = PlatformCredential.objects.for_org(org.id).filter(platform=PlatformCredential.Platform.FACEBOOK).first()
    tiktok_cred = PlatformCredential.objects.for_org(org.id).filter(platform=PlatformCredential.Platform.TIKTOK).first()

    if request.method == "POST":
        if "save_facebook" in request.POST:
            app_id = (request.POST.get("facebook_app_id") or "").strip()
            new_secret = (request.POST.get("facebook_app_secret") or "").strip()

            existing = (fb_cred.credentials if fb_cred else {}) or {}
            app_secret = new_secret or existing.get("app_secret", "")

            credentials = {
                "app_id": app_id,
                "app_secret": app_secret,
            }

            fb_cred, _ = PlatformCredential.objects.update_or_create(
                organization=org,
                platform=PlatformCredential.Platform.FACEBOOK,
                defaults={
                    "credentials": credentials,
                    "is_configured": bool(app_id and app_secret),
                    "test_result": PlatformCredential.TestResult.UNTESTED,
                    "tested_at": None,
                },
            )

            if fb_cred.is_configured:
                messages.success(request, "Facebook credentials saved.")
            else:
                messages.warning(
                    request,
                    "Saved, but Facebook is still not configured (missing App ID or App Secret).",
                )

            return redirect("credentials:list")

        if "save_ayrshare" in request.POST:
            new_api_key = (request.POST.get("ayrshare_api_key") or "").strip()
            new_profile_key = (request.POST.get("ayrshare_profile_key") or "").strip()

            existing = (tiktok_cred.credentials if tiktok_cred else {}) or {}
            api_key = new_api_key or existing.get("api_key", "")
            profile_key = new_profile_key or existing.get("profile_key", "")

            credentials = {
                "api_key": api_key,
                "profile_key": profile_key,
            }

            tiktok_cred, _ = PlatformCredential.objects.update_or_create(
                organization=org,
                platform=PlatformCredential.Platform.TIKTOK,
                defaults={
                    "credentials": credentials,
                    "is_configured": bool(api_key),
                    "test_result": PlatformCredential.TestResult.UNTESTED,
                    "tested_at": None,
                },
            )

            if tiktok_cred.is_configured:
                messages.success(request, "Ayrshare settings saved for TikTok.")
            else:
                messages.warning(request, "Saved, but Ayrshare is still not configured (missing API key).")

            return redirect("credentials:list")

    fb_values = (fb_cred.credentials if fb_cred else {}) or {}
    tiktok_values = (tiktok_cred.credentials if tiktok_cred else {}) or {}

    return render(
        request,
        "credentials/list.html",
        {
            "settings_active": "credentials",
            "facebook_app_id": fb_values.get("app_id", ""),
            "facebook_has_secret": bool(fb_values.get("app_secret")),
            "facebook_is_configured": bool(fb_cred and fb_cred.is_configured),
            "ayrshare_has_api_key": bool(tiktok_values.get("api_key")),
            "ayrshare_has_profile_key": bool(tiktok_values.get("profile_key")),
            "ayrshare_is_configured": bool(tiktok_cred and tiktok_cred.is_configured),
        },
    )
