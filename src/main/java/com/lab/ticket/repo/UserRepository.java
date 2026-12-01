package com.lab.ticket.repo;

import com.lab.ticket.domain.Role;
import com.lab.ticket.domain.User;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;

public interface UserRepository extends JpaRepository<User, Long> {

    Optional<User> findByUsername(String username);

    List<User> findByRoleInAndActiveTrueOrderByIdAsc(List<Role> roles);

    List<User> findByRoleOrderByIdAsc(Role role);

    List<User> findAllByOrderByIdAsc();
}
