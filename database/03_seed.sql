USE talentmatch;
INSERT INTO roles (name) VALUES ('admin'), ('recruiter'), ('candidate');

INSERT INTO skills (name, category) VALUES
 ('Python','Language'),('Java','Language'),('JavaScript','Language'),('TypeScript','Language'),('C++','Language'),
 ('C#','Language'),('Go','Language'),('SQL','Database'),('MySQL','Database'),('PostgreSQL','Database'),
 ('MongoDB','Database'),('React','Frontend'),('Angular','Frontend'),('Vue.js','Frontend'),('HTML','Frontend'),
 ('CSS','Frontend'),('Tailwind CSS','Frontend'),('Node.js','Backend'),('FastAPI','Backend'),('Django','Backend'),
 ('Flask','Backend'),('Spring Boot','Backend'),('REST API','Backend'),('GraphQL','Backend'),
 ('Docker','DevOps'),('Kubernetes','DevOps'),('AWS','Cloud'),('Azure','Cloud'),('GCP','Cloud'),('Git','DevOps'),
 ('CI/CD','DevOps'),('Linux','DevOps'),('Pandas','Data'),('NumPy','Data'),('scikit-learn','Data'),
 ('TensorFlow','Data'),('PyTorch','Data'),('Machine Learning','Data'),('Data Analysis','Data'),
 ('Power BI','Data'),('Tableau','Data'),('Excel','Data'),('Plotly','Data'),('Pytest','Testing'),
 ('Selenium','Testing'),('Agile','Process'),('Scrum','Process'),('Communication','Soft skill'),
 ('Leadership','Soft skill'),('Project Management','Soft skill'),('Figma','Design'),('Redis','Database'),
 ('Kafka','Backend'),('Microservices','Backend'),('Cybersecurity','Security'),('Networking','Security');
