from rest_framework import serializers
from .models import (
    Competition, Club, Player, Game, ClubGame,
    Appearance, GameEvent, GameLineup, PlayerValuation, Transfer
)


class CompetitionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Competition
        fields = '__all__'


class ClubSerializer(serializers.ModelSerializer):
    class Meta:
        model = Club
        fields = ['club_id', 'name', 'domestic_competition_id', 'coach_name', 'last_season']


class PlayerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Player
        fields = [
            'player_id', 'first_name', 'last_name', 'name',
            'position', 'sub_position', 'foot', 'height_in_cm',
            'country_of_citizenship', 'date_of_birth', 'last_season',
            'current_club_name', 'market_value_in_eur', 'highest_market_value_in_eur',
            'image_url'
        ]


class PlayerValuationSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlayerValuation
        fields = '__all__'


class GameSerializer(serializers.ModelSerializer):
    class Meta:
        model = Game
        fields = '__all__'


class GameLineupSerializer(serializers.ModelSerializer):
    class Meta:
        model = GameLineup
        fields = '__all__'


class GameEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = GameEvent
        fields = '__all__'


class AppearanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Appearance
        fields = '__all__'


class TransferSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transfer
        fields = '__all__'
