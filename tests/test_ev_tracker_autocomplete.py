import unittest
from unittest.mock import patch

from cogs.commands.box_group_command import Box_Group
from cogs.commands.shop_command_group import ServerShop
from cogs.commands.ev_tracker_group import EvTrackerGroup
from utils.cache.cache_list import market_value_cache, pokemon_list_cache
from utils.database import market_value_db
from utils.group_func.market_alert.parsers import resolve_pokemon_input


class EvTrackerAutocompleteTests(unittest.IsolatedAsyncioTestCase):
    def test_database_autocomplete_is_used_for_add_item_commands(self):
        for command in (ServerShop.add_shop_item, Box_Group.add_box_item):
            with self.subTest(command=command.name):
                self.assertIs(
                    command._params["item_name"].autocomplete,
                    market_value_db.pokemon_autocomplete,
                )

    async def test_database_forms_are_suggested_and_resolved(self):
        entries = {
            "mega zygarde": {"pokemon": "mega zygarde", "dex_number": 7335},
            "shiny mega zygarde": {
                "pokemon": "shiny mega zygarde",
                "dex_number": 7336,
            },
            "pikachu": {"pokemon": "pikachu", "dex_number": 25},
        }
        with (
            patch.dict(market_value_cache, entries, clear=True),
            patch.dict(pokemon_list_cache, {}, clear=True),
            patch.object(market_value_db, "POKEMON_AUTOCOMPLETE_INDEX", []),
            patch.object(market_value_db, "espeon_log"),
            patch("utils.function.pokemon_func.debug_log"),
        ):
            market_value_db.build_pokemon_list_from_cache()
            autocomplete = EvTrackerGroup.ev_tracker_add._params["pokemon"].autocomplete

            for name, entry in entries.items():
                with self.subTest(name=name):
                    choices = await autocomplete(None, name)
                    self.assertIn(
                        (f"{name.title()} #{entry['dex_number']}", name),
                        [(choice.name, choice.value) for choice in choices],
                    )
                    self.assertEqual(
                        resolve_pokemon_input(name)[2:], (entry["dex_number"], None)
                    )

            choices = await autocomplete(None, "7336")
            self.assertIn("shiny mega zygarde", [choice.value for choice in choices])

            choices = await autocomplete(None, "pikachu")
            self.assertEqual(
                sum(choice.name == "Pikachu #25" for choice in choices), 1
            )

            choices = await autocomplete(None, "eevee")
            self.assertTrue(any(choice.name.startswith("Eevee #") for choice in choices))

            choices = await autocomplete(None, "notarealpokemon")
            self.assertEqual(
                [(choice.name, choice.value) for choice in choices],
                [("No matches found", "notarealpokemon")],
            )


if __name__ == "__main__":
    unittest.main()
