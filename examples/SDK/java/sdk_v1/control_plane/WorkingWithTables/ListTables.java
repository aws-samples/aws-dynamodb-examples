package com.example.myapp;

import software.amazon.awssdk.services.dynamodb.DynamoDbClient;
import software.amazon.awssdk.services.dynamodb.model.ListTablesResponse;

public class ListTables {

    public static void main(String[] args) {
        // Create Client
        DynamoDbClient client = DynamoDbClient.builder().build();
        client.listTablesPaginator().stream()
              .flatMap(response -> response.tableNames().stream())
              .forEach(System.out::println);
    }
}
