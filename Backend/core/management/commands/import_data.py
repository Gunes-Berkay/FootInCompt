"""
Management command to import all CSV datasets into the SQLite database.
Usage: python manage.py import_data
Optimized for large files using bulk_create with batch_size.
"""
import csv
import os
from datetime import datetime, date
from django.core.management.base import BaseCommand
from django.conf import settings
from django.db import transaction


def parse_float(val):
    try:
        return float(val) if val not in ('', None) else None
    except (ValueError, TypeError):
        return None


def parse_int(val):
    try:
        return int(float(val)) if val not in ('', None) else None
    except (ValueError, TypeError):
        return None


def parse_date(val):
    if not val or val.strip() == '':
        return None
    for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d'):
        try:
            return datetime.strptime(val.strip(), fmt).date()
        except ValueError:
            continue
    return None


def parse_bool(val):
    if val in ('', None):
        return None
    try:
        return bool(int(val))
    except (ValueError, TypeError):
        return None


class Command(BaseCommand):
    help = 'Import all CSV datasets into the SQLite database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--batch-size', type=int, default=5000,
            help='Batch size for bulk_create operations (default: 5000)'
        )
        parser.add_argument(
            '--skip-existing', action='store_true',
            help='Skip import if table already has records'
        )

    def handle(self, *args, **options):
        datasets_dir = settings.DATASETS_DIR
        batch_size = options['batch_size']
        skip_existing = options['skip_existing']

        self.stdout.write(self.style.SUCCESS(f'Datasets dir: {datasets_dir}'))

        import_order = [
            ('competitions.csv', self._import_competitions),
            ('clubs.csv', self._import_clubs),
            ('players.csv', self._import_players),
            ('games.csv', self._import_games),
            ('club_games.csv', self._import_club_games),
            ('player_valuations.csv', self._import_player_valuations),
            ('appearances.csv', self._import_appearances),
            ('game_events.csv', self._import_game_events),
            ('game_lineups.csv', self._import_game_lineups),
            ('transfers.csv', self._import_transfers),
        ]

        for filename, import_fn in import_order:
            filepath = os.path.join(datasets_dir, filename)
            if not os.path.exists(filepath):
                self.stdout.write(self.style.WARNING(f'  Skipping {filename} (not found)'))
                continue
            self.stdout.write(f'Importing {filename}...')
            try:
                import_fn(filepath, batch_size, skip_existing)
                self.stdout.write(self.style.SUCCESS(f'  ✓ {filename} done'))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'  ✗ {filename} failed: {e}'))
                import traceback
                traceback.print_exc()

    def _import_competitions(self, filepath, batch_size, skip_existing):
        from core.models import Competition
        if skip_existing and Competition.objects.exists():
            self.stdout.write('  Skipping (already imported)')
            return
        Competition.objects.all().delete()
        objs = []
        with open(filepath, encoding='utf-8') as f:
            for row in csv.DictReader(f):
                objs.append(Competition(
                    competition_id=row['competition_id'],
                    competition_code=row.get('competition_code', ''),
                    name=row.get('name', ''),
                    sub_type=row.get('sub_type', ''),
                    type=row.get('type', ''),
                    country_id=parse_int(row.get('country_id')),
                    country_name=row.get('country_name', ''),
                    domestic_league_code=row.get('domestic_league_code', ''),
                    confederation=row.get('confederation', ''),
                    total_clubs=parse_int(row.get('total_clubs')),
                    url=row.get('url', ''),
                ))
        Competition.objects.bulk_create(objs, batch_size=batch_size, ignore_conflicts=True)
        self.stdout.write(f'  Inserted {len(objs)} competitions')

    def _import_clubs(self, filepath, batch_size, skip_existing):
        from core.models import Club
        if skip_existing and Club.objects.exists():
            self.stdout.write('  Skipping (already imported)')
            return
        Club.objects.all().delete()
        objs = []
        with open(filepath, encoding='utf-8') as f:
            for row in csv.DictReader(f):
                objs.append(Club(
                    club_id=int(row['club_id']),
                    club_code=row.get('club_code', ''),
                    name=row.get('name', ''),
                    domestic_competition_id=row.get('domestic_competition_id') or None,
                    squad_size=parse_int(row.get('squad_size')),
                    average_age=parse_float(row.get('average_age')),
                    foreigners_number=parse_int(row.get('foreigners_number')),
                    foreigners_percentage=parse_float(row.get('foreigners_percentage')),
                    national_team_players=parse_int(row.get('national_team_players')),
                    stadium_name=row.get('stadium_name', ''),
                    stadium_seats=parse_int(row.get('stadium_seats')),
                    net_transfer_record=row.get('net_transfer_record', ''),
                    coach_name=row.get('coach_name', ''),
                    last_season=parse_int(row.get('last_season')),
                    url=row.get('url', ''),
                ))
        Club.objects.bulk_create(objs, batch_size=batch_size, ignore_conflicts=True)
        self.stdout.write(f'  Inserted {len(objs)} clubs')

    def _import_players(self, filepath, batch_size, skip_existing):
        from core.models import Player
        if skip_existing and Player.objects.exists():
            self.stdout.write('  Skipping (already imported)')
            return
        Player.objects.all().delete()
        objs = []
        with open(filepath, encoding='utf-8') as f:
            for row in csv.DictReader(f):
                objs.append(Player(
                    player_id=int(row['player_id']),
                    first_name=row.get('first_name', ''),
                    last_name=row.get('last_name', ''),
                    name=row.get('name', ''),
                    last_season=parse_int(row.get('last_season')),
                    current_club_id=parse_int(row.get('current_club_id')),
                    player_code=row.get('player_code', ''),
                    country_of_birth=row.get('country_of_birth', ''),
                    city_of_birth=row.get('city_of_birth', ''),
                    country_of_citizenship=row.get('country_of_citizenship', ''),
                    date_of_birth=parse_date(row.get('date_of_birth')),
                    sub_position=row.get('sub_position', ''),
                    position=row.get('position', ''),
                    foot=row.get('foot', ''),
                    height_in_cm=parse_int(row.get('height_in_cm')),
                    contract_expiration_date=parse_date(row.get('contract_expiration_date')),
                    agent_name=row.get('agent_name', ''),
                    image_url=row.get('image_url', ''),
                    international_caps=parse_int(row.get('international_caps')),
                    international_goals=parse_int(row.get('international_goals')),
                    current_national_team_id=parse_int(row.get('current_national_team_id')),
                    url=row.get('url', ''),
                    current_club_domestic_competition_id=row.get('current_club_domestic_competition_id') or None,
                    current_club_name=row.get('current_club_name', ''),
                    market_value_in_eur=parse_float(row.get('market_value_in_eur')),
                    highest_market_value_in_eur=parse_float(row.get('highest_market_value_in_eur')),
                ))
        Player.objects.bulk_create(objs, batch_size=batch_size, ignore_conflicts=True)
        self.stdout.write(f'  Inserted {len(objs)} players')

    def _import_games(self, filepath, batch_size, skip_existing):
        from core.models import Game
        if skip_existing and Game.objects.exists():
            self.stdout.write('  Skipping (already imported)')
            return
        Game.objects.all().delete()
        objs = []
        with open(filepath, encoding='utf-8') as f:
            for row in csv.DictReader(f):
                objs.append(Game(
                    game_id=int(row['game_id']),
                    competition_id=row.get('competition_id') or None,
                    season=parse_int(row.get('season')),
                    round=row.get('round', ''),
                    date=parse_date(row.get('date')),
                    home_club_id=parse_int(row.get('home_club_id')),
                    away_club_id=parse_int(row.get('away_club_id')),
                    home_club_goals=parse_int(row.get('home_club_goals')),
                    away_club_goals=parse_int(row.get('away_club_goals')),
                    home_club_position=parse_int(row.get('home_club_position')),
                    away_club_position=parse_int(row.get('away_club_position')),
                    home_club_manager_name=row.get('home_club_manager_name', ''),
                    away_club_manager_name=row.get('away_club_manager_name', ''),
                    stadium=row.get('stadium', ''),
                    attendance=parse_int(row.get('attendance')),
                    referee=row.get('referee', ''),
                    url=row.get('url', ''),
                    home_club_formation=row.get('home_club_formation', ''),
                    away_club_formation=row.get('away_club_formation', ''),
                    home_club_name=row.get('home_club_name', ''),
                    away_club_name=row.get('away_club_name', ''),
                    aggregate=row.get('aggregate', ''),
                    competition_type=row.get('competition_type', ''),
                ))
        Game.objects.bulk_create(objs, batch_size=batch_size, ignore_conflicts=True)
        self.stdout.write(f'  Inserted {len(objs)} games')

    def _import_club_games(self, filepath, batch_size, skip_existing):
        from core.models import ClubGame
        if skip_existing and ClubGame.objects.exists():
            self.stdout.write('  Skipping (already imported)')
            return
        ClubGame.objects.all().delete()
        objs = []
        with open(filepath, encoding='utf-8') as f:
            for row in csv.DictReader(f):
                objs.append(ClubGame(
                    game_id=int(row['game_id']),
                    club_id=int(row['club_id']),
                    own_goals=parse_int(row.get('own_goals')),
                    own_position=parse_int(row.get('own_position')),
                    own_manager_name=row.get('own_manager_name', ''),
                    opponent_id=parse_int(row.get('opponent_id')),
                    opponent_goals=parse_int(row.get('opponent_goals')),
                    opponent_position=parse_int(row.get('opponent_position')),
                    opponent_manager_name=row.get('opponent_manager_name', ''),
                    hosting=row.get('hosting', ''),
                    is_win=parse_bool(row.get('is_win')),
                ))
        ClubGame.objects.bulk_create(objs, batch_size=batch_size, ignore_conflicts=True)
        self.stdout.write(f'  Inserted {len(objs)} club_games')

    def _import_appearances(self, filepath, batch_size, skip_existing):
        from core.models import Appearance
        if skip_existing and Appearance.objects.exists():
            self.stdout.write('  Skipping (already imported)')
            return
        Appearance.objects.all().delete()
        objs = []
        i = 0
        with open(filepath, encoding='utf-8') as f:
            for row in csv.DictReader(f):
                objs.append(Appearance(
                    appearance_id=row['appearance_id'],
                    game_id=int(row['game_id']),
                    player_id=int(row['player_id']),
                    player_club_id=parse_int(row.get('player_club_id')),
                    player_current_club_id=parse_int(row.get('player_current_club_id')),
                    date=parse_date(row.get('date')),
                    player_name=row.get('player_name', ''),
                    competition_id=row.get('competition_id') or None,
                    yellow_cards=parse_int(row.get('yellow_cards')) or 0,
                    red_cards=parse_int(row.get('red_cards')) or 0,
                    goals=parse_int(row.get('goals')) or 0,
                    assists=parse_int(row.get('assists')) or 0,
                    minutes_played=parse_int(row.get('minutes_played')) or 0,
                ))
                i += 1
                if len(objs) >= batch_size:
                    Appearance.objects.bulk_create(objs, batch_size=batch_size, ignore_conflicts=True)
                    objs = []
                    self.stdout.write(f'  ...{i} appearances processed')
        if objs:
            Appearance.objects.bulk_create(objs, batch_size=batch_size, ignore_conflicts=True)
        self.stdout.write(f'  Total {i} appearances')

    def _import_game_events(self, filepath, batch_size, skip_existing):
        from core.models import GameEvent
        if skip_existing and GameEvent.objects.exists():
            self.stdout.write('  Skipping (already imported)')
            return
        GameEvent.objects.all().delete()
        objs = []
        i = 0
        with open(filepath, encoding='utf-8') as f:
            for row in csv.DictReader(f):
                objs.append(GameEvent(
                    game_event_id=row['game_event_id'],
                    date=parse_date(row.get('date')),
                    game_id=int(row['game_id']),
                    minute=parse_int(row.get('minute')),
                    type=row.get('type', ''),
                    club_id=parse_int(row.get('club_id')),
                    club_name=row.get('club_name', ''),
                    player_id=parse_int(row.get('player_id')),
                    description=row.get('description', ''),
                    player_in_id=parse_int(row.get('player_in_id')),
                    player_assist_id=parse_int(row.get('player_assist_id')),
                ))
                i += 1
                if len(objs) >= batch_size:
                    GameEvent.objects.bulk_create(objs, batch_size=batch_size, ignore_conflicts=True)
                    objs = []
                    self.stdout.write(f'  ...{i} game_events processed')
        if objs:
            GameEvent.objects.bulk_create(objs, batch_size=batch_size, ignore_conflicts=True)
        self.stdout.write(f'  Total {i} game_events')

    def _import_game_lineups(self, filepath, batch_size, skip_existing):
        from core.models import GameLineup
        if skip_existing and GameLineup.objects.exists():
            self.stdout.write('  Skipping (already imported)')
            return
        GameLineup.objects.all().delete()
        objs = []
        i = 0
        with open(filepath, encoding='utf-8') as f:
            for row in csv.DictReader(f):
                objs.append(GameLineup(
                    game_lineups_id=row['game_lineups_id'],
                    date=parse_date(row.get('date')),
                    game_id=int(row['game_id']),
                    player_id=parse_int(row.get('player_id')),
                    club_id=parse_int(row.get('club_id')),
                    player_name=row.get('player_name', ''),
                    type=row.get('type', ''),
                    position=row.get('position', ''),
                    number=parse_int(row.get('number')),
                    team_captain=parse_bool(row.get('team_captain')) or False,
                ))
                i += 1
                if len(objs) >= batch_size:
                    GameLineup.objects.bulk_create(objs, batch_size=batch_size, ignore_conflicts=True)
                    objs = []
                    self.stdout.write(f'  ...{i} lineups processed')
        if objs:
            GameLineup.objects.bulk_create(objs, batch_size=batch_size, ignore_conflicts=True)
        self.stdout.write(f'  Total {i} lineups')

    def _import_player_valuations(self, filepath, batch_size, skip_existing):
        from core.models import PlayerValuation
        if skip_existing and PlayerValuation.objects.exists():
            self.stdout.write('  Skipping (already imported)')
            return
        PlayerValuation.objects.all().delete()
        objs = []
        seen = set()
        with open(filepath, encoding='utf-8') as f:
            for row in csv.DictReader(f):
                key = (row['player_id'], row['date'])
                if key in seen:
                    continue
                seen.add(key)
                objs.append(PlayerValuation(
                    player_id=int(row['player_id']),
                    date=parse_date(row['date']),
                    market_value_in_eur=parse_float(row.get('market_value_in_eur')),
                    current_club_name=row.get('current_club_name', ''),
                    current_club_id=parse_int(row.get('current_club_id')),
                    player_club_domestic_competition_id=row.get('player_club_domestic_competition_id') or None,
                ))
        PlayerValuation.objects.bulk_create(objs, batch_size=batch_size, ignore_conflicts=True)
        self.stdout.write(f'  Inserted {len(objs)} player_valuations')

    def _import_transfers(self, filepath, batch_size, skip_existing):
        from core.models import Transfer
        if skip_existing and Transfer.objects.exists():
            self.stdout.write('  Skipping (already imported)')
            return
        Transfer.objects.all().delete()
        objs = []
        with open(filepath, encoding='utf-8') as f:
            for row in csv.DictReader(f):
                objs.append(Transfer(
                    player_id=int(row['player_id']),
                    transfer_date=parse_date(row.get('transfer_date')),
                    transfer_season=row.get('transfer_season', ''),
                    from_club_id=parse_int(row.get('from_club_id')),
                    to_club_id=parse_int(row.get('to_club_id')),
                    from_club_name=row.get('from_club_name', ''),
                    to_club_name=row.get('to_club_name', ''),
                    transfer_fee=parse_float(row.get('transfer_fee')),
                    market_value_in_eur=parse_float(row.get('market_value_in_eur')),
                    player_name=row.get('player_name', ''),
                ))
        Transfer.objects.bulk_create(objs, batch_size=batch_size, ignore_conflicts=True)
        self.stdout.write(f'  Inserted {len(objs)} transfers')
