# Звіт з лабораторної роботи №6

## Загальна інформація
- ПІБ студента: Шипкін Денис.
- Група: ІПЗ-32.
- Рівень виконання: 3.

# РІВЕНЬ 1
## Завдання 1: Створити коректну схему документів для всіх колекцій з валідацією.
Для початку уточню, що моя БД буде лежати у Docker-і, тому початково її треба з'єднати з Docker-ом. Для цього я створив в MongoDB Compass нове підключення до mongodb://localhost:27018.
Далі я прописав команду: docker run --name Lab7 -d -p 27018:27017 mongo:latest, де:
- Lab7 - назва контейнеру;
- 27018 - порт, до якого підключається контейнер.
І лише після цього всього я приступив до стоврення колекцій.
В MongoDB Compass прописав use blog_system. Далі через VS Code можна перейти в термінал MongoDB за допомогою команди:
docker exec -it Lab7 mongosh blog_system
І вже далі я буду все прописувати в терміналі VS Code.
```js
db.createCollection("users", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: ["username", "email", "password_hash", "role", "created_at"],
      properties: {
        username: {
          bsonType: "string",
          minLength: 3,
          maxLength: 30,
          description: "Ім'я користувача має бути рядком від 3 до 30 символів"
        },
        email: {
          bsonType: "string",
          pattern: "^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$",
          description: "Email має відповідати стандартному формату"
        },
        password_hash: {
          bsonType: "string",
          minLength: 60,
          description: "Хеш пароля обов'язковий"
        },
        role: {
          enum: ["admin", "author", "reader"],
          description: "Роль має бути одна з: admin, author, reader"
        },
        status: {
          enum: ["active", "suspended", "deleted"],
          description: "Статус користувача"
        },
        created_at: {
          bsonType: "date",
          description: "Дата створення обов'язкова"
        }
      }
    }
  }
});

db.createCollection("posts", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: ["title", "content", "author", "created_at", "status"],
      properties: {
        title: {
          bsonType: "string",
          minLength: 3,
          maxLength: 200,
          description: "Назва має бути від 3 до 200 символів"
        },
        slug: {
          bsonType: "string",
          pattern: "^[a-z0-9-]+$",
          description: "Slug має містити тільки малі літери, цифри та дефіси"
        },
        content: {
          bsonType: "string",
          minLength: 100,
          description: "Контент має містити мінімум 100 символів"
        },
        author: {
          bsonType: "object",
          required: ["user_id", "username"],
          properties: {
            user_id: { bsonType: "objectId" },
            username: { bsonType: "string" }
          }
        },
        status: {
          enum: ["draft", "published", "archived"],
          description: "Статус посту"
        },
        created_at: {
          bsonType: "date"
        }
      }
    }
  }
});

db.createCollection("categories", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: ["name", "slug", "created_at"],
      properties: {
        name: {
          bsonType: "string",
          minLength: 2,
          maxLength: 50
        },
        slug: {
          bsonType: "string",
          pattern: "^[a-z0-9-]+$"
        },
        created_at: {
          bsonType: "date"
        }
      }
    }
  }
});
```


## Завдання 2: Заповнення бази даних реалістичними даними згідно вимог.
Далі необхідно заповнити БД валідними даними:
```js
function generateUsers(count) {
  const roles = ["admin", "author", "reader"];
  const users = [];

  for (let i = 0; i < count; i++) {
    users.push({
      username: `user${i + 1}`,
      email: `user${i + 1}@blog.com`,
      password_hash: "$2a$10$O1234567890123456789012345678901234567890123456789012345",
      role: roles[Math.floor(Math.random() * roles.length)],
      profile: {
        full_name: `Користувач ${i + 1}`,
        bio: `Біографія користувача ${i + 1}`,
        avatar_url: `https://api.dicebear.com/7.x/avataaars/svg?seed=${i}`,
        website: i % 3 === 0 ? `https://user${i + 1}.com` : null
      },
      statistics: {
        posts_count: 0,
        comments_count: 0
      },
      created_at: new Date(Date.now() - Math.random() * 365 * 24 * 60 * 60 * 1000),
      last_login: new Date(),
      status: "active"
    });
  }
  return users;
}

const users = generateUsers(20);
db.users.insertMany(users);

const authors = db.users.find({ role: "author" }).toArray();

const categories = [
  { name: "Веброзробка", slug: "web-development", description: "Статті про веброзробку" },
  { name: "Мобільні додатки", slug: "mobile-apps", description: "Розробка мобільних додатків" },
  { name: "Бази даних", slug: "databases", description: "NoSQL та SQL бази даних" },
  { name: "DevOps", slug: "devops", description: "Автоматизація та CI/CD" },
  { name: "Штучний інтелект", slug: "ai", description: "ML та AI технології" },
  { name: "Хмарні технології", slug: "cloud", description: "AWS, Azure, Google Cloud" },
  { name: "Безпека", slug: "security", description: "Кібербезпека та захист даних" },
  { name: "UX/UI", slug: "ux-ui", description: "Дизайн інтерфейсів" },
  { name: "Архітектура ПЗ", slug: "architecture", description: "Patterns та Best Practices" },
  { name: "Тестування", slug: "testing", description: "Методології тестування" }
];

categories.forEach(cat => {
  cat.created_at = new Date();
  cat.statistics = { posts_count: 0 };
});

db.categories.insertMany(categories);
const categoryDocs = db.categories.find().toArray();

if (authors.length > 0) {
    function generatePosts(count, authors, categories) {
      const tags = [
        "javascript", "python", "mongodb", "react", "nodejs",
        "docker", "kubernetes", "aws", "typescript", "vue"
      ];
      const posts = [];

      for (let i = 0; i < count; i++) {
        const author = authors[Math.floor(Math.random() * authors.length)];
        const category = categories[Math.floor(Math.random() * categories.length)];
        const postTags = [];
        const tagsCount = Math.floor(Math.random() * 3) + 1;

        for (let j = 0; j < tagsCount; j++) {
          const tag = tags[Math.floor(Math.random() * tags.length)];
          if (!postTags.includes(tag)) postTags.push(tag);
        }

        const createdDate = new Date(Date.now() - Math.random() * 180 * 24 * 60 * 60 * 1000);

        posts.push({
          title: `Стаття ${i + 1}: Цікава тема про програмування`,
          slug: `article-${i + 1}-programming-topic`,
          content: `Це детальний контент статті номер ${i + 1}. Тут розглядаються важливі аспекти сучасної розробки програмного забезпечення. Lorem ipsum dolor sit amet, consectetur adipiscing elit. Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua. Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris nisi ut aliquip ex ea commodo consequat.`,
          excerpt: `Короткий опис статті ${i + 1}`,
          author: {
            user_id: author._id,
            username: author.username
          },
          category: {
            category_id: category._id,
            name: category.name
          },
          tags: postTags,
          featured_image: `https://picsum.photos/800/400?random=${i}`,
          status: "published",
          comments: [],
          statistics: {
            views: Math.floor(Math.random() * 1000),
            likes: Math.floor(Math.random() * 100),
            comments_count: 0
          },
          created_at: createdDate,
          updated_at: createdDate,
          published_at: createdDate
        });
      }
      return posts;
    }

    const posts = generatePosts(50, authors, categoryDocs);
    db.posts.insertMany(posts);

    const allPosts = db.posts.find().toArray();
    const allUsers = db.users.find().toArray();

    allPosts.forEach(post => {
      const commentsCount = Math.floor(Math.random() * 8) + 1;
      const comments = [];

      for (let i = 0; i < commentsCount; i++) {
        const commentAuthor = allUsers[Math.floor(Math.random() * allUsers.length)];
        comments.push({
          comment_id: new ObjectId(),
          author: {
            user_id: commentAuthor._id,
            username: commentAuthor.username
          },
          text: `Це коментар ${i + 1} до статті. Дуже цікава думка про тему.`,
          created_at: new Date(post.created_at.getTime() + Math.random() * 30 * 24 * 60 * 60 * 1000),
          status: "approved",
          likes: Math.floor(Math.random() * 20)
        });
      }

      db.posts.updateOne(
        { _id: post._id },
        {
          $set: { comments: comments },
          $inc: { "statistics.comments_count": comments.length }
        }
      );
    });
}
```

Після цього валідні дані будуть вставлені.


## Завдання 3: Розробка агрегаційних запитів для статистики.
### 1: Топ 10 авторів за кількістю постів.
```js
db.posts.aggregate([
  { $match: { status: "published" } },
  {
    $group: {
      _id: "$author.user_id",
      username: { $first: "$author.username" },
      posts_count: { $sum: 1 },
      total_views: { $sum: "$statistics.views" },
      total_likes: { $sum: "$statistics.likes" }
    }
  },
  { $sort: { posts_count: -1 } },
  { $limit: 10 },
  {
    $project: {
      _id: 0,
      author_id: "$_id",
      username: 1,
      posts_count: 1,
      total_views: 1,
      total_likes: 1,
      avg_views_per_post: { $divide: ["$total_views", "$posts_count"] }
    }
  }
]);
```
### Результат:
![alt text](images/image.png)
![alt text](images/image-1.png)

### 2: Популярні категорії.
```js
db.posts.aggregate([
  { $match: { status: "published" } },
  {
    $group: {
      _id: "$category.category_id",
      category_name: { $first: "$category.name" },
      posts_count: { $sum: 1 },
      total_views: { $sum: "$statistics.views" },
      avg_likes: { $avg: "$statistics.likes" }
    }
  },
  { $sort: { posts_count: -1 } },
  {
    $project: {
      _id: 0,
      category_name: 1,
      posts_count: 1,
      total_views: 1,
      avg_likes: { $round: ["$avg_likes", 2] }
    }
  }
]);
```
### Результат:

![alt text](images/image-2.png)
![alt text](images/image-3.png)

### 3: Розподіл постів за тегами.
```js
db.posts.aggregate([
  { $match: { status: "published" } },
  { $unwind: "$tags" },
  {
    $group: {
      _id: "$tags",
      count: { $sum: 1 },
      avg_views: { $avg: "$statistics.views" }
    }
  },
  { $sort: { count: -1 } },
  { $limit: 10 },
  {
    $project: {
      _id: 0,
      tag: "$_id",
      posts_count: "$count",
      avg_views: { $round: ["$avg_views", 0] }
    }
  }
]);
```
### Результат:
![alt text](images/image-4.png)


## Завдання 4: Створення індексів для оптимізації.
Індекси необхідні для пришвидшення запитів.
```js
db.users.createIndex({ username: 1 }, { unique: true });
db.users.createIndex({ email: 1 }, { unique: true });
db.users.createIndex({ created_at: -1 });

db.posts.createIndex({ slug: 1 }, { unique: true });
db.posts.createIndex({ "author.user_id": 1, created_at: -1 });
db.posts.createIndex({ "category.category_id": 1, status: 1 });
db.posts.createIndex({ status: 1, published_at: -1 });
db.posts.createIndex({ tags: 1 });
db.posts.createIndex({ title: "text", content: "text", excerpt: "text" });

db.categories.createIndex({ slug: 1 }, { unique: true });
db.categories.createIndex({ name: 1 }, { unique: true });
```



# РІВЕНЬ 2
Так як зміни надто масштабні, я у форматі відео просто покажу, як саме працює нововведення відповідно до завдання.

## Завдання 1: Система тегів з пошуком за множинними тегами.
<video controls src="images/Tegs.mp4" title="Title"></video>
Опис: при натисненні на тег, воно автоматично буде видавати лише ті статті, які мають цей тег.

## Завдання 2: Повнотекстовий пошук за назвою та змістом.
<video controls src="images/Search.mp4" title="Title"></video>

## Завдання 3: Система рейтингів з лайками/дизлайками.
<video controls src="images/Likes.mp4" title="Title"></video>

## Завдання 6: Модерація коментарів.
<video controls src="images/Comentary.mp4" title="Title"></video>

## Завдання 7: Сторити веб-форму для додавання постів.
<video controls src="images/New_post.mp4" title="Title"></video>



# РІВЕНЬ 3
## Завдання 6: Реалізувати RESTful API для взаємодії.
У мене реалізовані 4 основні методи: GET, POST, PUT та DELETE.
Найкраще перевіряти роботу API через додаток Postman:

### Метод GET:
![alt text](images/image-5.png)
Це далеко не весь список того, що виводиться.

### Метод POST:
![alt text](images/image-6.png)

### Метод PUT(з цим самим новоствореним об'єктом):
![alt text](images/image-7.png)
Варто звернути увагу на URL-адресу: вкінці додався ID того об'єкта, який ми змінюємо.

### Метод DELETE:
![alt text](images/image-8.png)
Аналогічно і тут: вкінці URL-адреси вказуєтсья той ID, який необхідно видалити.


## Завдання 5: Реалізувати аналітичну панель з візуалізацією.
Для цього була створена нова сторінка "analytics.html", роботу якої я показав у відео нижче:
<video controls src="images/Analytics.mp4" title="Title"></video>