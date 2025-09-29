from dataclasses import dataclass, field
import json
from collections import defaultdict
import os
from typing import Generator, List, Optional, Tuple
from pathlib import Path


def load_battle_history(file_path: Path) -> Generator[Tuple[str, str], None, None]:
    with open(file_path, "r", encoding="utf-8", errors="ignore") as file:
        data = json.load(file)
        key = "gen3ou"
        assert key in data, f"Expected key '{key}' not found in JSON data"
        battle_list = data.get(key)
        for battle_id in battle_list:
            battle_string = battle_list[battle_id]
            yield battle_id, battle_string


@dataclass
class PokemonInfo:
    player: str = ""
    name: str = ""
    species: str = ""
    moves: List[str] = field(default_factory=list)

    def __str__(self) -> str:
        return f"{self.name} ({self.species}) - Moves: {', '.join(self.moves)}"


def parse_battle_string(battle_string: str) -> Tuple[dict, dict]:
    lines = battle_string.strip().split("\n")
    p1_known_pokemon = defaultdict(PokemonInfo)
    p2_known_pokemon = defaultdict(PokemonInfo)
    for i, line in enumerate(lines):
        sections = line.split("|")
        if len(sections) < 3:
            continue
        if sections[1] == "switch":
            # Example line: |switch|p1a: Gengui|Gengar, L50|100/100
            pokemon_info = sections[2].split(": ")
            if len(pokemon_info) == 2:
                player = pokemon_info[0]  # e.g., 'p1a'
                nickname = pokemon_info[1].strip()  # e.g., 'Gengui'
                name_parts = sections[3].split(", ")
                if len(name_parts) >= 1:
                    pokemon_name = name_parts[0]  # e.g., 'Gengar'
                    if player.startswith("p1"):
                        if nickname not in p1_known_pokemon:
                            p1_known_pokemon[nickname] = PokemonInfo(
                                player=player,
                                name=nickname,
                                species=pokemon_name,
                            )
                    else:
                        if nickname not in p2_known_pokemon:
                            p2_known_pokemon[nickname] = PokemonInfo(
                                player=player,
                                name=nickname,
                                species=pokemon_name,
                            )
        elif sections[1] == "move":
            # |move|p1a: Medicham|Brick Break|p2a: Skarmory
            # |move|p2a: I love my choppa|Earthquake|p1a: Magneton
            pokemon_info = sections[2].split(": ")
            if len(pokemon_info) == 2:
                player = pokemon_info[0]  # e.g., 'p1a'
                nickname = pokemon_info[1].strip()  # e.g., 'Medicham'
                move_name = sections[3].strip()  # e.g., 'Brick Break'
                if player.startswith("p1"):
                    if (
                        nickname in p1_known_pokemon
                        and move_name not in p1_known_pokemon[nickname].moves
                    ):
                        p1_known_pokemon[nickname].moves.append(move_name)
                else:
                    if (
                        nickname in p2_known_pokemon
                        and move_name not in p2_known_pokemon[nickname].moves
                    ):
                        p2_known_pokemon[nickname].moves.append(move_name)
    return p1_known_pokemon, p2_known_pokemon


def get_elos_from_battle_string(battle_string: str) -> Tuple[int | None, int | None]:
    lines = battle_string.strip().split("\n")
    p1_elo, p2_elo = None, None
    for line in lines:
        # Example line:  |player|p1|saymiki|266|1430
        sections = line.split("|")
        if len(sections) < 6:
            continue
        if sections[1] == "player":
            # |p1|
            player = sections[2]
            # |1430|
            elo = sections[5]
            if not elo.isdigit():
                continue
            if player == "p1":
                p1_elo = int(elo)
            elif player == "p2":
                p2_elo = int(elo)
    return p1_elo, p2_elo


def parse_args():
    import argparse

    parser = argparse.ArgumentParser(
        description="Parse battle history and extract Pokémon info"
    )
    parser.add_argument(
        "file_paths",
        type=str,
        help="Paths to the JSON files containing battle history",
        nargs="+",
    )
    parser.add_argument(
        "--output_dir",
        type=str,
        default="battles",
        help="Directory to save the output text files",
    )
    parser.add_argument(
        "--min_elo",
        type=int,
        default=1000,
        help="Minimum ELO rating to filter battles (default: 1000, includes all games)",
    )
    return parser.parse_args()


class UsageStatistics:
    def __init__(self):
        self.pokemon_usage = defaultdict(int)
        self.move_usage = defaultdict(lambda: defaultdict(int))

    def record_battle(self, pokemon: dict):
        for p in pokemon.values():
            self.pokemon_usage[p.species] += 1
            for move in p.moves:
                self.move_usage[p.species][move] += 1

    def print_statistics(self, total_battles: Optional[int] = None):
        output_str: str = ""
        output_str += "Pokémon Usage:\n"
        for species, count in sorted(
            self.pokemon_usage.items(), key=lambda x: x[1], reverse=True
        ):
            number = (
                f" ({count})"
                if total_battles is None
                else f" ({count}, {count / total_battles:.2%})"
            )
            output_str += f"{species}: {number}\n"
        output_str += "\nMove Usage:\n"
        for species, moves in self.move_usage.items():
            for move, count in sorted(moves.items(), key=lambda x: x[1], reverse=True):
                pokemon_count = self.pokemon_usage[species]
                number = f" {move} {count} ({count / pokemon_count:.2%})"
                output_str += f"{species}: {number}\n"
        output_str += "\nMove Usage:\n"

        return output_str


if __name__ == "__main__":
    args = parse_args()
    Path(args.output_dir).mkdir(parents=True, exist_ok=True)
    file_paths = [Path(p) for p in args.file_paths]
    stats = UsageStatistics()
    i = 0
    for file_path in file_paths:
        for id, battle in load_battle_history(file_path):
            p1_pokemon, p2_pokemon = parse_battle_string(battle)
            p1_elo, p2_elo = get_elos_from_battle_string(battle)
            print(f"Processing battle {i}: ID={id}, P1 ELO={p1_elo}, P2 ELO={p2_elo}")
            # Save string to a text file
            with open(f"{args.output_dir}/{id}.txt", "w", encoding="utf-8") as out_file:
                out_file.write(battle)
            if p1_elo is not None and p1_elo >= args.min_elo:
                i += 1
                with open(
                    f"{args.output_dir}/{id}_p1.txt", "w", encoding="utf-8"
                ) as out_file:
                    for p in p1_pokemon.values():
                        out_file.write(str(p) + "\n")
                stats.record_battle(p1_pokemon)
            if p2_elo is not None and p2_elo >= args.min_elo:
                i += 1
                with open(
                    f"{args.output_dir}/{id}_p2.txt", "w", encoding="utf-8"
                ) as out_file:
                    for p in p2_pokemon.values():
                        out_file.write(str(p) + "\n")
                stats.record_battle(p2_pokemon)

    stats_str = stats.print_statistics(i)
    with open(
        f"{args.output_dir}/usage_stats.txt",
        "w",
        encoding="utf-8",
    ) as stats_file:
        stats_file.write(stats_str)
