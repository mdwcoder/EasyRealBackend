DEFAULT_PERMISSIONS = [
    "users:read", "users:create", "users:update", "users:delete",
    "roles:read", "roles:create", "roles:update", "roles:delete",
    "groups:read", "groups:create", "groups:update", "groups:delete",
    "generated:read", "generated:create", "generated:update", "generated:delete",
    "admin:access",
]

DEFAULT_ROLES = {
    "superadmin": DEFAULT_PERMISSIONS,
    "admin": [
        "users:read", "users:create", "users:update", "users:delete",
        "roles:read", "roles:create", "roles:update", "roles:delete",
        "groups:read", "groups:create", "groups:update", "groups:delete",
        "generated:read", "generated:create", "generated:update", "generated:delete",
        "admin:access",
    ],
    "manager": ["users:read", "generated:read", "generated:create", "generated:update"],
    "editor": ["generated:read", "generated:create", "generated:update"],
    "user": ["generated:read"],
    "readonly": ["generated:read"],
}

DEFAULT_GROUPS = {
    "administrators": ["admin"],
    "managers": ["manager"],
    "editors": ["editor"],
    "users": ["user"],
    "guests": ["readonly"],
}
