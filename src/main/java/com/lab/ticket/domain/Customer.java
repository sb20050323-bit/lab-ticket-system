package com.lab.ticket.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.time.LocalDateTime;

@Entity
@Table(name = "customers")
@Getter
@Setter
@NoArgsConstructor
public class Customer {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "user_id")
    private Long userId;

    @Column(name = "org_name", nullable = false, length = 100)
    private String orgName;

    @Column(name = "contact_name", nullable = false, length = 32)
    private String contactName;

    @Column(nullable = false, length = 20)
    private String phone = "";

    @Column(nullable = false, length = 64)
    private String email = "";

    @Column(nullable = false, length = 200)
    private String address = "";

    @Column(name = "org_type", nullable = false, length = 16)
    private String orgType = "企业";

    @Column(name = "created_at", nullable = false)
    private LocalDateTime createdAt = LocalDateTime.now();
}
