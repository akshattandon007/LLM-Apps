"""Label Generation Agent — creates QR-code return labels.

Generates QR-code return labels for supported retailers.
Falls back to printable label instructions for others.

Uses the qrcode library to generate scannable return labels.
In production, this would integrate with AfterShip or retailer APIs
for prepaid labels; for standalone use it generates custom QR codes
with embedded return URLs.
"""

import os

from models import LabelType, Purchase, ReturnAction, ReturnPolicy, ReturnStatus

LABEL_OUTPUT_DIR = os.path.expanduser("~/.return-pilot/labels")


class LabelGen:
    """Generates return labels for purchases."""

    def __init__(self):
        os.makedirs(LABEL_OUTPUT_DIR, exist_ok=True)

    @staticmethod
    def _retailer_return_url(retailer: str, order_number: str) -> str | None:
        """Generate the return portal URL for a retailer."""
        urls = {
            "amazon": "https://www.amazon.com/gp/css/returns/home.html/ref=cs_returns_home",
            "walmart": "https://www.walmart.com/account/returns",
            "target": "https://www.target.com/account/returns",
            "bestbuy": "https://www.bestbuy.com/account/orders",
            "nike": "https://www.nike.com/members/orders",
            "zara": "https://www.zara.com/us/en/account/orders",
            "apple": "https://www.apple.com/support/returns",
            "gap": "https://www.gap.com/account/orders",
            "etsy": "https://www.etsy.com/your/purchases",
            "shein": "https://www.shein.com/user/orders",
            "ulta": "https://www.ulta.com/account/orders",
            "sephora": "https://www.sephora.com/account/orders",
        }
        return urls.get(retailer.lower())

    def generate_qr_label(self, purchase: Purchase) -> str | None:
        """Generate a QR code label for a purchase return.

        Creates a QR image that encodes the retailer's return URL
        plus the order number for quick scanning.

        Returns:
            Path to the generated label file, or None on failure.

        """
        try:
            import qrcode
            from PIL import Image

            return_url = self._retailer_return_url(
                purchase.retailer, purchase.order_number
            )
            if not return_url:
                return None

            # Append order number as query param for tracking
            qr_data = f"{return_url}?order={purchase.order_number}"

            qr = qrcode.QRCode(
                version=2,
                error_correction=qrcode.constants.ERROR_CORRECT_H,
                box_size=10,
                border=4,
            )
            qr.add_data(qr_data)
            qr.make(fit=True)

            img = qr.make_image(fill_color="black", back_color="white")

            # Add label text banner at top
            label_path = os.path.join(LABEL_OUTPUT_DIR, f"return_{purchase.id}.png")

            # Create composite image with info text
            info_height = 60
            pil_img = (
                img.get_image()
                if hasattr(img, "get_image")
                else img._img
                if hasattr(img, "_img")
                else img
            )
            composite = Image.new(
                "RGB", (pil_img.width, pil_img.height + info_height), "white"
            )
            composite.paste(pil_img, (0, info_height))

            from PIL import ImageDraw, ImageFont

            draw = ImageDraw.Draw(composite)
            try:
                font = ImageFont.truetype(
                    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14
                )
            except OSError:
                font = ImageFont.load_default()

            draw.text(
                (10, 8),
                f"RETURN: {purchase.retailer.upper()} | Order: {purchase.order_number}",
                fill="black",
                font=font,
            )
            draw.text(
                (10, 30),
                f"Deadline: {purchase.deadline_date} | Scan to start return",
                fill="black",
                font=font,
            )

            composite.save(label_path)
            return label_path

        except ImportError:
            # qrcode or Pillow not installed
            return None

    def generate_printable_instructions(
        self, purchase: Purchase, policy: ReturnPolicy
    ) -> str:
        """Generate printable return instructions for the user."""
        label_path = os.path.join(LABEL_OUTPUT_DIR, f"instructions_{purchase.id}.txt")
        instructions = (
            f"{'=' * 50}\n"
            f"RETURN INSTRUCTIONS\n"
            f"{'=' * 50}\n\n"
            f"Retailer:  {purchase.retailer.title()}\n"
            f"Item:      {purchase.item_name}\n"
            f"Order #:   {purchase.order_number}\n"
            f"Deadline:  {purchase.deadline_date}\n"
            f"Price:     ${purchase.item_price:.2f}\n\n"
            f"LABEL TYPE: {policy.label_provided.value.replace('_', ' ').title()}\n"
            f"FREE RETURNS: {'Yes :)' if policy.free_returns else 'No — fee may apply'}\n\n"
            f"STEPS:\n"
            f"1. Visit {policy.retailer.title()} return portal\n"
            f"2. Enter order number: {purchase.order_number}\n"
            f"3. Select items to return\n"
            f"4. Print label or get QR code\n"
            f"5. Pack item securely\n"
            f"6. Drop at carrier or store\n\n"
            f"REFUND: Typically {policy.refund_processing_days}\n"
        )
        with open(label_path, "w", encoding="utf-8") as f:
            f.write(instructions)
        return label_path


def run(
    purchases: dict[str, Purchase], policies: dict[str, ReturnPolicy]
) -> list[ReturnAction]:
    """Generate labels for purchases that need them.

    Args:
        purchases: Purchase store (modified in-place with label paths).
        policies: For policy details.

    Returns:
        List of label-related actions.

    """
    actions = []
    gen = LabelGen()

    for pid, purchase in purchases.items():
        if purchase.status not in (
            ReturnStatus.DEADLINE_SOON,
            ReturnStatus.WITHIN_WINDOW,
        ):
            continue
        if purchase.return_label_path:
            continue  # already has a label

        policy = policies.get(purchase.retailer.lower())
        if not policy:
            continue

        # Generate label
        if policy.label_provided in (LabelType.QR_CODE, LabelType.PREPAID_LABEL):
            label_path = gen.generate_qr_label(purchase)
            if label_path:
                purchase.return_label_path = label_path
                actions.append(
                    ReturnAction(
                        agent_name="label_gen",
                        action_type="label_generated",
                        description=f"📱 Return label generated for {purchase.item_name} — scan QR to start return",
                        priority=1,
                        payload={"purchase_id": pid, "label_path": label_path},
                    )
                )
            else:
                # Fallback to printable
                label_path = gen.generate_printable_instructions(purchase, policy)
                purchase.return_label_path = label_path
                actions.append(
                    ReturnAction(
                        agent_name="label_gen",
                        action_type="instructions_generated",
                        description=f"📄 Printable return instructions for {purchase.item_name} saved to {label_path}",
                        priority=1,
                        payload={"purchase_id": pid, "label_path": label_path},
                    )
                )
        else:
            # Printable or in-store
            label_path = gen.generate_printable_instructions(purchase, policy)
            purchase.return_label_path = label_path
            actions.append(
                ReturnAction(
                    agent_name="label_gen",
                    action_type="instructions_generated",
                    description=f"📄 Return instructions for {purchase.item_name} saved to {label_path}",
                    priority=1,
                    payload={"purchase_id": pid, "label_path": label_path},
                )
            )

    return actions
