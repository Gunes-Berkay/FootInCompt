"""
Core models representing all CSV datasets as DB tables.
"""
from django.db import models


class Competition(models.Model):
    competition_id = models.CharField(max_length=20, primary_key=True)
    competition_code = models.CharField(max_length=100, blank=True)
    name = models.CharField(max_length=200)
    sub_type = models.CharField(max_length=100, blank=True)
    type = models.CharField(max_length=100, blank=True)
    country_id = models.IntegerField(null=True, blank=True)
    country_name = models.CharField(max_length=100, blank=True)
    domestic_league_code = models.CharField(max_length=20, blank=True)
    confederation = models.CharField(max_length=100, blank=True)
    total_clubs = models.IntegerField(null=True, blank=True)
    url = models.URLField(max_length=500, blank=True)

    class Meta:
        db_table = 'competitions'

    def __str__(self):
        return self.name


class Club(models.Model):
    club_id = models.IntegerField(primary_key=True)
    club_code = models.CharField(max_length=200, blank=True)
    name = models.CharField(max_length=200)
    domestic_competition = models.ForeignKey(
        Competition, on_delete=models.SET_NULL, null=True, blank=True, db_constraint=False,
        db_column='domestic_competition_id', related_name='clubs'
    )
    total_market_value = models.FloatField(null=True, blank=True)
    squad_size = models.IntegerField(null=True, blank=True)
    average_age = models.FloatField(null=True, blank=True)
    foreigners_number = models.IntegerField(null=True, blank=True)
    foreigners_percentage = models.FloatField(null=True, blank=True)
    national_team_players = models.IntegerField(null=True, blank=True)
    stadium_name = models.CharField(max_length=200, blank=True)
    stadium_seats = models.IntegerField(null=True, blank=True)
    net_transfer_record = models.CharField(max_length=50, blank=True)
    coach_name = models.CharField(max_length=200, blank=True)
    last_season = models.IntegerField(null=True, blank=True)
    url = models.URLField(max_length=500, blank=True)

    class Meta:
        db_table = 'clubs'

    def __str__(self):
        return self.name


class Player(models.Model):
    player_id = models.IntegerField(primary_key=True)
    first_name = models.CharField(max_length=200, blank=True)
    last_name = models.CharField(max_length=200, blank=True)
    name = models.CharField(max_length=200)
    last_season = models.IntegerField(null=True, blank=True)
    current_club = models.ForeignKey(
        Club, on_delete=models.SET_NULL, null=True, blank=True, db_constraint=False,
        db_column='current_club_id', related_name='players'
    )
    player_code = models.CharField(max_length=200, blank=True)
    country_of_birth = models.CharField(max_length=100, blank=True)
    city_of_birth = models.CharField(max_length=100, blank=True)
    country_of_citizenship = models.CharField(max_length=100, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    sub_position = models.CharField(max_length=100, blank=True)
    position = models.CharField(max_length=100, blank=True)
    foot = models.CharField(max_length=20, blank=True)
    height_in_cm = models.IntegerField(null=True, blank=True)
    contract_expiration_date = models.DateField(null=True, blank=True)
    agent_name = models.CharField(max_length=200, blank=True)
    image_url = models.URLField(max_length=500, blank=True)
    international_caps = models.IntegerField(null=True, blank=True)
    international_goals = models.IntegerField(null=True, blank=True)
    current_national_team_id = models.IntegerField(null=True, blank=True)
    url = models.URLField(max_length=500, blank=True)
    current_club_domestic_competition = models.ForeignKey(
        Competition, on_delete=models.SET_NULL, null=True, blank=True, db_constraint=False,
        db_column='current_club_domestic_competition_id', related_name='players'
    )
    current_club_name = models.CharField(max_length=200, blank=True)
    market_value_in_eur = models.FloatField(null=True, blank=True)
    highest_market_value_in_eur = models.FloatField(null=True, blank=True)

    class Meta:
        db_table = 'players'

    def __str__(self):
        return self.name


class Game(models.Model):
    game_id = models.IntegerField(primary_key=True)
    competition = models.ForeignKey(
        Competition, on_delete=models.SET_NULL, null=True, blank=True, db_constraint=False,
        db_column='competition_id', related_name='games'
    )
    season = models.IntegerField(null=True, blank=True)
    round = models.CharField(max_length=100, blank=True)
    date = models.DateField(null=True, blank=True)
    home_club = models.ForeignKey(
        Club, on_delete=models.SET_NULL, null=True, blank=True, db_constraint=False,
        db_column='home_club_id', related_name='home_games'
    )
    away_club = models.ForeignKey(
        Club, on_delete=models.SET_NULL, null=True, blank=True, db_constraint=False,
        db_column='away_club_id', related_name='away_games'
    )
    home_club_goals = models.IntegerField(null=True, blank=True)
    away_club_goals = models.IntegerField(null=True, blank=True)
    home_club_position = models.IntegerField(null=True, blank=True)
    away_club_position = models.IntegerField(null=True, blank=True)
    home_club_manager_name = models.CharField(max_length=200, blank=True)
    away_club_manager_name = models.CharField(max_length=200, blank=True)
    stadium = models.CharField(max_length=200, blank=True)
    attendance = models.IntegerField(null=True, blank=True)
    referee = models.CharField(max_length=200, blank=True)
    url = models.URLField(max_length=500, blank=True)
    home_club_formation = models.CharField(max_length=50, blank=True)
    away_club_formation = models.CharField(max_length=50, blank=True)
    home_club_name = models.CharField(max_length=200, blank=True)
    away_club_name = models.CharField(max_length=200, blank=True)
    aggregate = models.CharField(max_length=20, blank=True)
    competition_type = models.CharField(max_length=100, blank=True)

    class Meta:
        db_table = 'games'

    def __str__(self):
        return f"{self.home_club_name} vs {self.away_club_name} ({self.date})"


class ClubGame(models.Model):
    game = models.ForeignKey(Game, on_delete=models.CASCADE, db_constraint=False, db_column='game_id', related_name='club_games')
    club = models.ForeignKey(Club, on_delete=models.CASCADE, db_constraint=False, db_column='club_id', related_name='club_games')
    own_goals = models.IntegerField(null=True, blank=True)
    own_position = models.IntegerField(null=True, blank=True)
    own_manager_name = models.CharField(max_length=200, blank=True)
    opponent = models.ForeignKey(
        Club, on_delete=models.SET_NULL, null=True, blank=True, db_constraint=False,
        db_column='opponent_id', related_name='opponent_games'
    )
    opponent_goals = models.IntegerField(null=True, blank=True)
    opponent_position = models.IntegerField(null=True, blank=True)
    opponent_manager_name = models.CharField(max_length=200, blank=True)
    hosting = models.CharField(max_length=20, blank=True)
    is_win = models.BooleanField(null=True, blank=True)

    class Meta:
        db_table = 'club_games'
        unique_together = ('game', 'club')

    def __str__(self):
        return f"ClubGame: {self.club} in {self.game}"


class Appearance(models.Model):
    appearance_id = models.CharField(max_length=50, primary_key=True)
    game = models.ForeignKey(Game, on_delete=models.CASCADE, db_constraint=False, db_column='game_id', related_name='appearances')
    player = models.ForeignKey(Player, on_delete=models.CASCADE, db_constraint=False, db_column='player_id', related_name='appearances')
    player_club = models.ForeignKey(
        Club, on_delete=models.SET_NULL, null=True, blank=True, db_constraint=False,
        db_column='player_club_id', related_name='appearances'
    )
    player_current_club = models.ForeignKey(
        Club, on_delete=models.SET_NULL, null=True, blank=True, db_constraint=False,
        db_column='player_current_club_id', related_name='current_appearances'
    )
    date = models.DateField(null=True, blank=True)
    player_name = models.CharField(max_length=200, blank=True)
    competition = models.ForeignKey(
        Competition, on_delete=models.SET_NULL, null=True, blank=True, db_constraint=False,
        db_column='competition_id', related_name='appearances'
    )
    yellow_cards = models.IntegerField(default=0)
    red_cards = models.IntegerField(default=0)
    goals = models.IntegerField(default=0)
    assists = models.IntegerField(default=0)
    minutes_played = models.IntegerField(default=0)

    class Meta:
        db_table = 'appearances'

    def __str__(self):
        return f"{self.player_name} in game {self.game_id}"


class GameEvent(models.Model):
    game_event_id = models.CharField(max_length=100, primary_key=True)
    date = models.DateField(null=True, blank=True)
    game = models.ForeignKey(Game, on_delete=models.CASCADE, db_constraint=False, db_column='game_id', related_name='events')
    minute = models.IntegerField(null=True, blank=True)
    type = models.CharField(max_length=100, blank=True)
    club = models.ForeignKey(
        Club, on_delete=models.SET_NULL, null=True, blank=True, db_constraint=False,
        db_column='club_id', related_name='events'
    )
    club_name = models.CharField(max_length=200, blank=True)
    player = models.ForeignKey(
        Player, on_delete=models.SET_NULL, null=True, blank=True, db_constraint=False,
        db_column='player_id', related_name='events'
    )
    description = models.TextField(blank=True)
    player_in = models.ForeignKey(
        Player, on_delete=models.SET_NULL, null=True, blank=True, db_constraint=False,
        db_column='player_in_id', related_name='events_in'
    )
    player_assist = models.ForeignKey(
        Player, on_delete=models.SET_NULL, null=True, blank=True, db_constraint=False,
        db_column='player_assist_id', related_name='events_assist'
    )

    class Meta:
        db_table = 'game_events'

    def __str__(self):
        return f"{self.type} on min {self.minute} in game {self.game_id}"


class GameLineup(models.Model):
    game_lineups_id = models.CharField(max_length=100, primary_key=True)
    date = models.DateField(null=True, blank=True)
    game = models.ForeignKey(Game, on_delete=models.CASCADE, db_constraint=False, db_column='game_id', related_name='lineups')
    player = models.ForeignKey(
        Player, on_delete=models.SET_NULL, null=True, blank=True, db_constraint=False,
        db_column='player_id', related_name='lineups'
    )
    club = models.ForeignKey(
        Club, on_delete=models.SET_NULL, null=True, blank=True, db_constraint=False,
        db_column='club_id', related_name='lineups'
    )
    player_name = models.CharField(max_length=200, blank=True)
    type = models.CharField(max_length=50, blank=True)  # 'starting_lineup' or 'substitutes'
    position = models.CharField(max_length=100, blank=True)
    number = models.IntegerField(null=True, blank=True)
    team_captain = models.BooleanField(default=False)

    class Meta:
        db_table = 'game_lineups'

    def __str__(self):
        return f"{self.player_name} ({self.type}) in game {self.game_id}"


class PlayerValuation(models.Model):
    player = models.ForeignKey(Player, on_delete=models.CASCADE, db_constraint=False, db_column='player_id', related_name='valuations')
    date = models.DateField()
    market_value_in_eur = models.FloatField(null=True, blank=True)
    current_club_name = models.CharField(max_length=200, blank=True)
    current_club = models.ForeignKey(
        Club, on_delete=models.SET_NULL, null=True, blank=True, db_constraint=False,
        db_column='current_club_id', related_name='valuations'
    )
    player_club_domestic_competition = models.ForeignKey(
        Competition, on_delete=models.SET_NULL, null=True, blank=True, db_constraint=False,
        db_column='player_club_domestic_competition_id', related_name='valuations'
    )

    class Meta:
        db_table = 'player_valuations'
        unique_together = ('player', 'date')

    def __str__(self):
        return f"{self.player} valuation on {self.date}: {self.market_value_in_eur}"


class Transfer(models.Model):
    player = models.ForeignKey(Player, on_delete=models.CASCADE, db_constraint=False, db_column='player_id', related_name='transfers')
    transfer_date = models.DateField(null=True, blank=True)
    transfer_season = models.CharField(max_length=20, blank=True)
    from_club = models.ForeignKey(
        Club, on_delete=models.SET_NULL, null=True, blank=True, db_constraint=False,
        db_column='from_club_id', related_name='transfers_out'
    )
    to_club = models.ForeignKey(
        Club, on_delete=models.SET_NULL, null=True, blank=True, db_constraint=False,
        db_column='to_club_id', related_name='transfers_in'
    )
    from_club_name = models.CharField(max_length=200, blank=True)
    to_club_name = models.CharField(max_length=200, blank=True)
    transfer_fee = models.FloatField(null=True, blank=True)
    market_value_in_eur = models.FloatField(null=True, blank=True)
    player_name = models.CharField(max_length=200, blank=True)

    class Meta:
        db_table = 'transfers'

    def __str__(self):
        return f"{self.player_name}: {self.from_club_name} → {self.to_club_name}"
