package com.lab.ticket.security;

import com.lab.ticket.domain.Customer;
import com.lab.ticket.domain.User;
import com.lab.ticket.repo.CustomerRepository;
import com.lab.ticket.repo.UserRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.security.core.userdetails.UserDetails;
import org.springframework.security.core.userdetails.UserDetailsService;
import org.springframework.security.core.userdetails.UsernameNotFoundException;
import org.springframework.stereotype.Service;

@Service
@RequiredArgsConstructor
public class LoginUserService implements UserDetailsService {

    private final UserRepository userRepository;
    private final CustomerRepository customerRepository;

    @Override
    public UserDetails loadUserByUsername(String username) throws UsernameNotFoundException {
        User user = userRepository.findByUsername(username)
                .orElseThrow(() -> new UsernameNotFoundException("账号或密码错误"));
        Customer customer = customerRepository.findByUserId(user.getId()).orElse(null);
        return new LoginUser(user, customer);
    }
}
