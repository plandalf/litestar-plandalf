def sources(host="admin.plandalf.dev"):
    from .core import settings_for

    settings_for({"host": host})
    origin = "https://" + host
    stripe = ["https://js.stripe.com", "https://*.js.stripe.com"]
    paypal = "https://*.paypal.com"
    assets = "https://*.paypalobjects.com"
    fonts = "https://fonts.googleapis.com"
    static = "https://fonts.gstatic.com"
    return {
        "script-src-elem": [origin, *stripe, paypal, assets],
        "frame-src": [origin, *stripe, "https://hooks.stripe.com", paypal],
        "connect-src": [
            origin,
            "https://countdown.plandalf.dev",
            "https://api.stripe.com",
            paypal,
            fonts,
            static,
        ],
        "style-src-elem": ["'unsafe-inline'", fonts],
        "style-src-attr": ["'unsafe-inline'"],
        "font-src": ["data:", static],
        "img-src": [
            "data:",
            origin,
            "https://plandalf.dev",
            "https://*.r2.cloudflarestorage.com",
            assets,
        ],
    }
