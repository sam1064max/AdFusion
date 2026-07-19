"""Demo data generator for the AdFusion decision engine."""

from __future__ import annotations

import random
import uuid

from backend.models.schemas import CandidateAd, UserProfile

_CATEGORIES = [
    "tech", "fashion", "food", "travel", "finance", "health", "entertainment",
    "automotive", "education", "gaming", "fitness", "beauty", "home", "sports",
]

_CAMPAIGN_NAMES: dict[str, list[str]] = {
    "tech": [
        "CloudFlow Pro Launch", "DevSuite 2026 Campaign", "AI Monitor Holiday Push",
        "SmartHome Hub Awareness", "CyberShield Promo Q3",
    ],
    "fashion": [
        "Urban Threads Summer", "LuxeWear Rebrand", "StreetStyle Drop Collection",
        "EcoDenim Awareness", "SneakerVault Flash Sale",
    ],
    "food": [
        "FreshBite Meal Kits", "BrewCraft Coffee Launch", "GreenLeaf Delivery Promo",
        "TacoFiesta Loyalty Drive", "SweetCrust Bakery Awareness",
    ],
    "travel": [
        "SkyLine Airlines Summer", "WanderStay Hotel Deals", "TrailBlazer Tours Promo",
        "CruiseVista Holiday Push", "CityHop Pass Launch",
    ],
    "finance": [
        "VaultBank Digital Launch", "WealthPath Investment Promo", "QuickLoan Spring Drive",
        "CryptoVault Awareness", "InsureGuard Bundle Offer",
    ],
    "health": [
        "VitaBoost Supplement Push", "MediTrack App Launch", "PureSkin Skincare Promo",
        "MindfulMe Wellness Campaign", "FitGear Protein Awareness",
    ],
    "entertainment": [
        "StreamVerse Free Trial", "GameZone Tournament Promo", "CinePass Weekend Deals",
        "PodcastPlus Launch", "NeonArcade VR Campaign",
    ],
    "automotive": [
        "ElectraDrive EV Launch", "AutoGuard Insurance Promo", "TurboWash Detailing Push",
        "RideShare Plus Awareness", "TruckForge Commercial Campaign",
    ],
    "education": [
        "SkillUp Online Courses", "CodeNinjas Bootcamp Promo", "LangLeap App Launch",
        "DataCamp Pro Subscription", "ArtStudio Masterclass Push",
    ],
    "gaming": [
        "PixelForge RPG Launch", "ByteStrike Esports Promo", "QuestLog Subscription Push",
        "CloudPlay Beta Campaign", "NeonRacer Mobile Awareness",
    ],
    "fitness": [
        "IronPeak Gym Membership", "YogaFlow Studio Promo", "RunSpark App Campaign",
        "PowerLift Supplement Push", "CoreBurn Challenge Awareness",
    ],
    "beauty": [
        "GlowUp Skincare Launch", "HairVault Salon Promo", "NailArt Studio Campaign",
        "LashLux Mascara Push", "ScentStory Perfume Awareness",
    ],
    "home": [
        "CozyNest Furniture Launch", "CleanPro Cleaning Service", "GreenThumb Landscaping Promo",
        "SmartBrew Coffee Machine Push", "ZenSpace Home Office Campaign",
    ],
    "sports": [
        "SpeedForce Running Shoes", "CourtKing Basketball Promo", "TurfWar Soccer Campaign",
        "GolfPro Elite Membership", "SwimZone Pool Pass Push",
    ],
}

_CREATIVE_TEXTS: list[str] = [
    "Limited time offer - Save 30% today!",
    "Discover the future of {category}. Try free for 30 days.",
    "Join 10,000+ happy customers. Shop now.",
    "Premium quality at an unbeatable price.",
    "Transform your life with our latest innovation.",
    "Don't miss out - exclusive deal ends soon!",
    "Rated #1 by industry experts. Learn more.",
    "Start your journey today. Sign up free.",
]

_INTEREST_POOLS: list[list[str]] = [
    ["technology", "programming", "ai", "cloud", "startups"],
    ["fashion", "style", "beauty", "design", "luxury"],
    ["cooking", "recipes", "organic", "sustainable", "nutrition"],
    ["travel", "adventure", "photography", "culture", "hiking"],
    ["investing", "fintech", "crypto", "budgeting", "savings"],
    ["wellness", "meditation", "yoga", "mental-health", "nutrition"],
    ["gaming", "esports", "streaming", "anime", "vr"],
    ["cars", "ev", "motorsport", "diy", "engineering"],
    ["courses", "books", "languages", "coding", "research"],
    ["fitness", "running", "weightlifting", "crossfit", "swimming"],
]

_LOCATIONS: list[str] = [
    "San Francisco, CA", "New York, NY", "London, UK", "Tokyo, Japan",
    "Berlin, Germany", "Toronto, Canada", "Sydney, Australia", "Mumbai, India",
    "Paris, France", "São Paulo, Brazil", "Seoul, South Korea", "Austin, TX",
    "Seattle, WA", "Chicago, IL", "Amsterdam, Netherlands", "Singapore",
]

_TIME_BUCKETS: list[str] = ["morning", "afternoon", "evening", "night"]

_BROWSING_CATEGORIES: list[str] = [
    "tech-news", "product-reviews", "shopping", "social-media", "finance-tools",
    "travel-planning", "health-articles", "entertainment", "education", "gaming",
    "fitness-tracking", "beauty-tutorials", "home-improvement", "sports-news",
]


def _generate_ad_id() -> str:
    return f"ad-{uuid.uuid4().hex[:12]}"


def _generate_campaign_id() -> str:
    return f"camp-{uuid.uuid4().hex[:8]}"


def _generate_advertiser_id() -> str:
    return f"adv-{uuid.uuid4().hex[:8]}"


def generate_candidate_ads(count: int = 20) -> list[CandidateAd]:
    """Generate a diverse set of realistic candidate ads.

    Returns Pydantic ``CandidateAd`` models from ``backend.models.schemas``
    suitable for direct use in API request/response payloads.
    """
    ads: list[CandidateAd] = []

    for _ in range(count):
        category = random.choice(_CATEGORIES)
        campaign_names = _CAMPAIGN_NAMES[category]
        campaign_name = random.choice(campaign_names)
        campaign_id = _generate_campaign_id()
        advertiser_id = _generate_advertiser_id()

        bid_amount = round(random.uniform(0.50, 25.00), 2)
        predicted_ctr = round(random.uniform(0.005, 0.15), 4)
        quality_score = round(random.uniform(0.3, 1.0), 2)
        budget_remaining = round(random.uniform(100.0, 50_000.0), 2)

        objective = random.choice(["awareness", "consideration", "conversion", "retention"])
        status = random.choice(["active", "active", "active", "paused"])

        target_audience: dict[str, object] = {
            "age_min": random.choice([18, 21, 25, 30, 35]),
            "age_max": random.choice([35, 45, 55, 65]),
            "locations": random.sample(_LOCATIONS, k=random.randint(1, 3)),
            "devices": random.sample(
                ["mobile", "desktop", "tablet", "tv"], k=random.randint(1, 3)
            ),
        }

        creative_text = random.choice(_CREATIVE_TEXTS).format(category=category)

        ads.append(
            CandidateAd(
                ad_id=_generate_ad_id(),
                campaign_id=campaign_id,
                campaign_name=campaign_name,
                bid_amount=bid_amount,
                predicted_ctr=predicted_ctr,
                category=category,
                target_audience=target_audience,
                budget_remaining=budget_remaining,
                creative_text=creative_text,
                creative_url=f"https://cdn.adfusion.io/creatives/{campaign_id}.mp4",
                quality_score=quality_score,
                advertiser_id=advertiser_id,
                campaign_objective=objective,
                status=status,
            )
        )

    return ads


def generate_user_profiles(count: int = 5) -> list[UserProfile]:
    """Generate diverse user profiles for demo purposes.

    Returns Pydantic ``UserProfile`` models from ``backend.models.schemas``
    suitable for direct use in API request/response payloads.
    """
    profiles: list[UserProfile] = []

    for _ in range(count):
        age = random.randint(18, 65)
        location = random.choice(_LOCATIONS)
        interests = random.choice(_INTEREST_POOLS)
        device = random.choice(["mobile", "desktop", "tablet", "tv"])
        time_of_day = random.choice(_TIME_BUCKETS)
        browsing_history = random.sample(_BROWSING_CATEGORIES, k=random.randint(2, 6))
        session_id = f"sess-{uuid.uuid4().hex[:16]}"

        profiles.append(
            UserProfile(
                age=age,
                location=location,
                interests=interests,
                device=device,
                time_of_day=time_of_day,
                browsing_history=browsing_history,
                session_id=session_id,
            )
        )

    return profiles
