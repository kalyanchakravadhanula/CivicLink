from django.db import models


class JurisdictionKind(models.TextChoices):
    """Administrative level of a governance jurisdiction.

    Deliberately models Telangana-style structure WITHOUT conflating levels:
    a district is not an Assembly constituency, and neither is a municipality.
    """
    STATE = 'STATE', 'State'
    DISTRICT = 'DISTRICT', 'District'
    CONSTITUENCY = 'CONSTITUENCY', 'Assembly Constituency'
    MUNICIPALITY = 'MUNICIPALITY', 'Municipality / Municipal Corporation'
    METROPOLITAN = 'METROPOLITAN', 'Metropolitan Planning Authority'
    ZONE = 'ZONE', 'Municipal Zone'
    WARD = 'WARD', 'Ward'


class Jurisdiction(models.Model):
    """A structured governance jurisdiction (district, constituency, city, ...).

    Used to scope leadership accounts (District Authority, Constituency
    Representative, Ministers, Chief Minister) to the area they oversee.
    Complaints inherit a jurisdiction through their `Location`.
    """
    kind = models.CharField(max_length=20, choices=JurisdictionKind.choices)
    name = models.CharField(max_length=150)
    # Human-readable, unique, URL-safe-ish code (e.g. MEDCHAL_MALKAJGIRI).
    code = models.CharField(max_length=60, unique=True)
    # Denormalised scope keys so complaint scoping is a simple indexed filter.
    # A DISTRICT jurisdiction sets `district` only; a CONSTITUENCY sets both
    # `district` (parent) and `constituency`; a MUNICIPALITY sets `municipality`.
    district = models.CharField(max_length=100, blank=True, default='')
    constituency = models.CharField(max_length=100, blank=True, default='')
    municipality = models.CharField(max_length=120, blank=True, default='')
    parent = models.ForeignKey(
        'self', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='children'
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['kind', 'name']
        verbose_name_plural = 'jurisdictions'

    def __str__(self):
        return f"{self.get_kind_display()}: {self.name}"

    @property
    def scope_label(self):
        """Short human label of what this jurisdiction governs."""
        if self.kind == JurisdictionKind.STATE:
            return self.name
        if self.kind == JurisdictionKind.DISTRICT:
            return f"{self.name} District"
        if self.kind == JurisdictionKind.CONSTITUENCY:
            return f"{self.name} Assembly Constituency"
        if self.kind == JurisdictionKind.MUNICIPALITY:
            return self.name
        if self.kind == JurisdictionKind.ZONE:
            return f"{self.name} Zone"
        return self.name


class Location(models.Model):
    region = models.CharField(max_length=100, default='Metro Region')
    city = models.CharField(max_length=100, default='Metro City')
    zone = models.CharField(max_length=100)
    ward = models.CharField(max_length=100)
    area = models.CharField(max_length=150)
    # Governance jurisdiction this area belongs to (district / constituency /
    # municipality). Complaints inherit this scope for leadership visibility.
    jurisdiction = models.ForeignKey(
        'locations.Jurisdiction', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='locations'
    )
    latitude = models.FloatField(default=12.9716)
    longitude = models.FloatField(default=77.5946)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['city', 'zone', 'ward', 'area']

    def __str__(self):
        return f"{self.area}, {self.ward}, {self.zone}, {self.city}"
