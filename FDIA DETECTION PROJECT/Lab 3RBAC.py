from typing import Set, Dict

class Permission:
    def __init__(self, name: str):
        self.name = name

class Role:
    def __init__(self, name: str):
        self.name = name
        self.permissions: Set[Permission] = set()
    
    def add_permission(self, permission: Permission):
        self.permissions.add(permission)

class User:
    def __init__(self, username: str):
        self.username = username
        self.roles: Set[Role] = set()
    
    def assign_role(self, role: Role):
        self.roles.add(role)
    
    def has_permission(self, permission: Permission) -> bool:
        for role in self.roles:
            if permission in role.permissions:
                return True
        return False

class Resource:
    def __init__(self, name: str):
        self.name = name

class ACL:
    def __init__(self):
        self.user_permissions: Dict = {}
    
    def grant(self, user, resource, permission):
        self.user_permissions.setdefault(resource, {}).setdefault(user, set()).add(permission)
    
    def can_access(self, user, resource, permission) -> bool:
        # Check RBAC first
        if user.has_permission(permission):
            return True
        # Then check ACL override
        return permission in self.user_permissions.get(resource, {}).get(user, set())

class AuthSystem:
    def __init__(self, acl):
        self.acl = acl
    
    def can_access(self, user, resource, permission):
        return self.acl.can_access(user, resource, permission)

# Create permissions
read = Permission("read")
write = Permission("write")
delete = Permission("delete")

# Create roles
admin_role = Role("admin")
viewer_role = Role("viewer")
editor_role = Role("editor")

# Assign permissions to roles
admin_role.add_permission(read)
admin_role.add_permission(write)
admin_role.add_permission(delete)

viewer_role.add_permission(read)

editor_role.add_permission(read)
editor_role.add_permission(write)

# Create users
alice = User("alice")
bob = User("bob")
charlie = User("charlie")

# Assign roles
alice.assign_role(admin_role)
bob.assign_role(viewer_role)
charlie.assign_role(editor_role)

# Create resource
file1 = Resource("document.txt")

# Setup ACL
acl = ACL()
auth = AuthSystem(acl)

# Test access
print("=== RBAC Verification ===")
print(f"Alice delete: {auth.can_access(alice, file1, delete)}")
print(f"Bob delete: {auth.can_access(bob, file1, delete)}")
print(f"Charlie write: {auth.can_access(charlie, file1, write)}")

# ACL Override example
print("\n=== ACL Override ===")
print(f"Charlie write before override: {auth.can_access(charlie, file1, write)}")
acl.grant(charlie, file1, write)
print(f"Charlie write after ACL grant: {auth.can_access(charlie, file1, write)}")
# Add to existing code before testing
eve = User("eve")
eve.assign_role(viewer_role)  # Eve is only a viewer

print("\n=== Red Team: Privilege Escalation Attempt ===")
print(f"Eve delete (before attack): {auth.can_access(eve, file1, delete)}")

# Attack: Direct ACL manipulation
acl.grant(eve, file1, delete)
print(f"Eve delete (after ACL grant): {auth.can_access(eve, file1, delete)}")
class SecureACL(ACL):
    def __init__(self):
        super().__init__()
        self.audit_log = []
    
    def grant(self, user, resource, permission):
        print(f"[ALERT] ACL change: {user.username} granted {permission.name}")
        self.audit_log.append(f"{user.username} granted {permission.name} on {resource.name}")
        super().grant(user, resource, permission)
    
    def secure_grant(self, current_user, target_user, resource, permission):
        # Check if current_user has admin role
        has_admin = False
        for role in current_user.roles:
            if role.name == "admin":
                has_admin = True
                break
        
        if not has_admin:
            raise PermissionError(f"Access Denied: {current_user.username} is not admin. Only admins can modify ACL")
        
        print(f"[AUDIT] Admin {current_user.username} granted {permission.name} to {target_user.username}")
        self.audit_log.append(f"ADMIN: {current_user.username} granted {permission.name} to {target_user.username}")
        self.grant(target_user, resource, permission)

# Test the defense
print("\n=== Blue Team: Testing Access Control ===")
secure_acl = SecureACL()
secure_auth = AuthSystem(secure_acl)

# Try to grant permission as non-admin
try:
    secure_acl.secure_grant(eve, eve, file1, delete)
except PermissionError as e:
    print(f"BLOCKED: {e}")

# Proper admin access
admin_user = User("admin")
admin_user.assign_role(admin_role)
secure_acl.secure_grant(admin_user, eve, file1, delete)
print(f"Eve delete after admin grant: {secure_auth.can_access(eve, file1, delete)}")