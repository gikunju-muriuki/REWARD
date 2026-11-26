import os
import random
import time
from beem import Steem
from beem.account import Account

# =========================================================================
# GITHUB ACTIONS REWARD CLAIM & POWER-UP DELAY
# =========================================================================
# Delays execution by a random 1 to 15 minutes (60 to 900 seconds)
# so runs do not hit at a fixed, predictable second.
reward_delay_seconds = random.randint(60, 900)

print("Cloudflare cron handshake cleared.")
print(
    f"Jitter activated: Sleeping for {reward_delay_seconds / 60:.1f} minutes "
    "before claiming rewards and powering up STEEM..."
)
time.sleep(reward_delay_seconds)
# =========================================================================

# 1. Configuration variables
MY_ACCOUNT = "blog.god"

# Primary nodes come first; custom Cloudflare worker proxy is kept last as a fallback
STEEM_NODES = [
    "https://api.moecki.online",
    "https://api.campingclub.me",
    "https://api2.justyy.com",
    "https://api3.justyy.com",
    "https://steem-proxy.gikunju.workers.dev",
]

# 2. Extract private keys from environment / GitHub Secrets
MY_PRIVATE_POSTING_KEY = os.getenv("STEEM_POSTING_KEY")
MY_PRIVATE_ACTIVE_KEY = os.getenv("STEEM_ACTIVE_KEY")

if not MY_PRIVATE_POSTING_KEY and not MY_PRIVATE_ACTIVE_KEY:
    print("Error: Both STEEM_POSTING_KEY and STEEM_ACTIVE_KEY secrets are missing!")
    exit(1)

if not MY_PRIVATE_POSTING_KEY:
    print("Warning: STEEM_POSTING_KEY is missing; reward claiming will be skipped.")

if not MY_PRIVATE_ACTIVE_KEY:
    print("Warning: STEEM_ACTIVE_KEY is missing; STEEM power-up will be skipped.")

SIGNING_KEYS = [key for key in (MY_PRIVATE_POSTING_KEY, MY_PRIVATE_ACTIVE_KEY) if key]

try:
    print(f"Connecting to Steem nodes with fallback list ({len(STEEM_NODES)} endpoints)...")
    stm = Steem(node=STEEM_NODES, keys=SIGNING_KEYS)

    account = Account(MY_ACCOUNT, blockchain_instance=stm)

    # ---------------------------------------------------------------------
    # Step A: Claim pending rewards (STEEM, SBD, VESTS)
    # ---------------------------------------------------------------------
    reward_steem = account["reward_steem_balance"]
    reward_sbd = account["reward_sbd_balance"]
    reward_vests = account["reward_vesting_balance"]

    print(
        f"Pending Rewards -> STEEM: {reward_steem}, "
        f"SBD: {reward_sbd}, VESTS: {reward_vests}"
    )

    has_pending_rewards = (
        float(reward_steem) > 0
        or float(reward_sbd) > 0
        or float(reward_vests) > 0
    )

    if has_pending_rewards:
        if MY_PRIVATE_POSTING_KEY:
            print("Claiming accumulated rewards...")
            account.claim_reward_balance(
                reward_steem=reward_steem,
                reward_sbd=reward_sbd,
                reward_vests=reward_vests,
            )
            print("Rewards successfully claimed!")
            # Refresh account data so newly claimed liquid balances are reflected
            account.refresh()
            time.sleep(3)
        else:
            print("Skipping reward claim because STEEM_POSTING_KEY is not set.")
    else:
        print("No pending rewards found to claim.")

    # ---------------------------------------------------------------------
    # Step B: Power up liquid STEEM tokens into Steem Power (SBD untouched)
    # ---------------------------------------------------------------------
    liquid_steem = account["balance"]  # Liquid STEEM in wallet
    liquid_sbd = account["sbd_balance"]  # Liquid SBD (intentionally NOT powered up)
    steem_amount = float(liquid_steem)

    print(
        f"Wallet Balances -> Liquid STEEM: {liquid_steem}, "
        f"Liquid SBD: {liquid_sbd} (left untouched)"
    )

    if steem_amount > 0:
        if MY_PRIVATE_ACTIVE_KEY:
            print(f"Powering up {liquid_steem} into Steem Power for @{MY_ACCOUNT}...")
            account.transfer_to_vesting(liquid_steem, to=MY_ACCOUNT)
            print(f"Successfully powered up {liquid_steem} into Steem Power!")
        else:
            print(
                f"Found {liquid_steem} to power up, but STEEM_ACTIVE_KEY is missing. "
                "Skipping power-up."
            )
    else:
        print("No liquid STEEM in wallet to power up.")

except Exception as e:
    print(f"CRITICAL ERROR: Bot execution failed: {e}")
    exit(1)
