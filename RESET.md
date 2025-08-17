<!-- CLEAR POSTGRES -->

psql "postgres://newsapp:newsapp_password@localhost:5432/newsdb" -c "DELETE FROM user_interactions;"
psql "postgres://newsapp:newsapp_password@localhost:5432/newsdb" -c "DELETE FROM ads;"
psql "postgres://newsapp:newsapp_password@localhost:5432/newsdb" -c "DELETE FROM articles;"

<!-- DROP TABLES -->

psql "postgres://newsapp:newsapp_password@localhost:5432/newsdb" -c "DROP TABLE user_interactions;"
psql "postgres://newsapp:newsapp_password@localhost:5432/newsdb" -c "DROP TABLE ads;"
psql "postgres://newsapp:newsapp_password@localhost:5432/newsdb" -c "DROP TABLE articles;"

<!-- CLEAR GEN AI -->

rm -rf ./data/vector_store/articles.faiss
rm -rf ./data/vector_store/ads.faiss
rm -rf ./data/vector_store/users.faiss

<!-- CLEAR RABBITMQ -->

sudo rabbitmqadmin purge queue name=content.embed.upsert
sudo rabbitmqadmin purge queue name=events.user.view
