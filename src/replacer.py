# This helper makes fake replacements and remembers them, so repeated
# PII values always get the same stand-in throughout the document.

import random 
from faker import Faker


class ReplacementEngine:

    def __init__(self, seed: int = None):
        self.fake = Faker("en_IN")
        if seed is not None:
            Faker.seed(seed)
            random.seed(seed)
        self.mapping = {}

    def generate_replacement(self, entity_type: str) -> str:

        if entity_type == "PERSON":
            return self.fake.name()

        if entity_type == "EMAIL":
            return self.fake.email()

        if entity_type == "PHONE":
            return self.fake.phone_number()

        if entity_type == "ORGANIZATION":
            return self.fake.company()

        if entity_type == "LOCATION":
            return self.fake.city()

        if entity_type == "DATE":
            return self.fake.date(pattern="%d/%m/%Y")

        if entity_type == "SSN":
            return (
                f"{random.randint(100, 999)}-"
                f"{random.randint(10, 99)}-"
                f"{random.randint(1000, 9999)}"
            )

        if entity_type == "CREDIT_CARD":
            return " ".join(
                f"{random.randint(0, 9999):04d}" for _ in range(4)
            )

        if entity_type == "IP_ADDRESS":
            return (
                f"10.{random.randint(0, 255)}."
                f"{random.randint(0, 255)}."
                f"{random.randint(1, 254)}"
            )

        return "[REDACTED]"

    def get_replacement(self, original: str, entity_type: str) -> str:
        # If we have seen this exact value before, reuse the same fake
        # replacement instead of generating a new one.
        key = (entity_type, original)

        if key not in self.mapping:
            self.mapping[key] = self.generate_replacement(entity_type)

        return self.mapping[key]
