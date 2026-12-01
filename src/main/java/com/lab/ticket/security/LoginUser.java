package com.lab.ticket.security;

import com.lab.ticket.domain.Customer;
import com.lab.ticket.domain.Role;
import com.lab.ticket.domain.User;
import com.lab.ticket.repo.CustomerRepository;
import lombok.Getter;
import org.springframework.security.core.GrantedAuthority;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.userdetails.UserDetails;

import java.util.Collection;
import java.util.List;

/** 登录主体：除账号口令外还带上角色与所属客户档案 id，便于对象级权限判断。 */
@Getter
public class LoginUser implements UserDetails {

    private final Long id;
    private final String username;
    private final String password;
    private final String name;
    private final Role role;
    private final boolean active;
    private final Long customerId;

    public LoginUser(User user, Customer customer) {
        this.id = user.getId();
        this.username = user.getUsername();
        this.password = user.getPasswordHash();
        this.name = user.getName();
        this.role = user.getRole();
        this.active = Boolean.TRUE.equals(user.getActive());
        this.customerId = customer == null ? null : customer.getId();
    }

    @Override
    public Collection<? extends GrantedAuthority> getAuthorities() {
        return List.of(new SimpleGrantedAuthority("ROLE_" + role.name()));
    }

    @Override
    public boolean isAccountNonExpired() {
        return true;
    }

    @Override
    public boolean isAccountNonLocked() {
        return active;
    }

    @Override
    public boolean isCredentialsNonExpired() {
        return true;
    }

    @Override
    public boolean isEnabled() {
        return active;
    }

    public boolean isStaff() {
        return role.isStaff();
    }
}
