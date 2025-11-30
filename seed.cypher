// Karir
CREATE (red:Karir {name:"Red Team Specialist"})
CREATE (blue:Karir {name:"Blue Team Specialist"})
CREATE (soc:Karir {name:"SOC Analyst"})
CREATE (pentest:Karir {name:"Penetration Tester"})
CREATE (forensic:Karir {name:"Digital Forensic Investigator"})

// Skill / Minat
CREATE (net:Skill {name:"Networking"})
CREATE (prog:Skill {name:"Programming"})
CREATE (linux:Skill {name:"Linux"})
CREATE (win:Skill {name:"Windows Security"})
CREATE (incident:Skill {name:"Incident Response"})
CREATE (malware:Skill {name:"Malware Analysis"})
CREATE (reverse:Skill {name:"Reverse Engineering"})
CREATE (cloud:Skill {name:"Cloud Security"})
CREATE (risk:Skill {name:"Risk Management"})
CREATE (policy:Skill {name:"Security Policy"})

// Relasi Skill -> (networking butuh untuk soc analyst)
// butuh -> wajib memiliki skill itu!
CREATE (net)-[:BUTUH]->(soc)
CREATE (prog)-[:BUTUH]->(pentest)
CREATE (linux)-[:BUTUH]->(pentest)
CREATE (incident)-[:BUTUH]->(blue)
CREATE (malware)-[:BUTUH]->(forensic)
CREATE (reverse)-[:BUTUH]->(red)
CREATE (cloud)-[:BUTUH]->(blue)
CREATE (risk)-[:BUTUH]->(blue)
CREATE (policy)-[:BUTUH]->(soc)

// Learning Path (urutan skill)
// Makna requires : starting point skill tertentu untuk masuk ke learning path.
// Makna pre : Skill A prasyarat untuk belajar Skill B.
CREATE (pentest)-[:REQUIRES]->(net)
CREATE (net)-[:PREREQUISITE]->(linux)
CREATE (linux)-[:PREREQUISITE]->(prog)
CREATE (prog)-[:PREREQUISITE]->(reverse)

CREATE (soc)-[:REQUIRES]->(net)
CREATE (net)-[:PREREQUISITE]->(incident)
CREATE (incident)-[:PREREQUISITE]->(cloud)

CREATE (forensic)-[:REQUIRES]->(win)
CREATE (win)-[:PREREQUISITE]->(malware)
CREATE (malware)-[:PREREQUISITE]->(reverse)

// kalau mau nambah red / blue path learning : 
// Blue Team Specialist learning path
CREATE (blue)-[:REQUIRES]->(incident)
CREATE (incident)-[:PREREQUISITE]->(cloud)
CREATE (cloud)-[:PREREQUISITE]->(risk)
CREATE (risk)-[:PREREQUISITE]->(policy)

// Red Team Specialist learning path
CREATE (red)-[:REQUIRES]->(prog)
CREATE (prog)-[:PREREQUISITE]->(reverse)
CREATE (reverse)-[:PREREQUISITE]->(linux)
CREATE (linux)-[:PREREQUISITE]->(net)

// ini jalankan kedua!
// update merge : 
// Learning Path untuk Blue Team Specialist (karena harus ada 1 requires minimal untuk bisa jadi sebuah path)
MATCH (blue:Karir {name:"Blue Team Specialist"}),
      (net:Skill {name:"Networking"}),
      (incident:Skill {name:"Incident Response"}),
      (cloud:Skill {name:"Cloud Security"}),
      (risk:Skill {name:"Risk Management"}),
      (policy:Skill {name:"Security Policy"})
MERGE (blue)-[:REQUIRES]->(net)
MERGE (net)-[:PREREQUISITE]->(incident)
MERGE (incident)-[:PREREQUISITE]->(cloud)
MERGE (cloud)-[:PREREQUISITE]->(risk)
MERGE (risk)-[:PREREQUISITE]->(policy);

// red team
MERGE (pentestSkill:Skill {name: "Penetration Testing"})
MERGE (exploitSkill:Skill {name: "Exploitation"})
MERGE (reverse:Skill {name: "Reverse Engineering"})
MERGE (red:Karir {name: "Red Team Specialist"})
MERGE (red)-[:REQUIRES]->(pentestSkill)
MERGE (red)-[:REQUIRES]->(exploitSkill)
MERGE (red)-[:REQUIRES]->(reverse);

//3. review
CREATE (:User {id: 'u1', name: 'Alif'})
CREATE (:Review {rating: 5, comment: 'Sangat membantu!', created_at: datetime()})
CREATE (:System {name: 'CareerPathCyberSecurity'})
CREATE (u:User {id: 'u1'})-[:WROTE]->(r:Review {rating: 5, comment: 'Sangat membantu!', created_at: datetime()})
CREATE (r)-[:REVIEWS]->(s:System {name: 'CareerPathCyberSecurity'});

//4. tools dan certified
// ==== Skill & Career dasar (sudah ada di seed lama) ====

// ==== Tambahkan Tool dasar ====
CREATE (:Tool {name: 'Wireshark'});
CREATE (:Tool {name: 'Nmap'});
CREATE (:Tool {name: 'Burp Suite'});
CREATE (:Tool {name: 'Metasploit'});
CREATE (:Tool {name: 'Splunk'});
CREATE (:Tool {name: 'Kali Linux'});

// ==== Tambahkan Cert dasar ====
CREATE (:Cert {name: 'CEH'});
CREATE (:Cert {name: 'CompTIA Security+'});
CREATE (:Cert {name: 'OSCP'});
CREATE (:Cert {name: 'CCSP'});
CREATE (:Cert {name: 'CISSP'});
CREATE (:Cert {name: 'GCIH'});

//5. relasi awal cert and tools
// Cert → Karir
MATCH (c:Cert {name:'OSCP'}), (k:Karir {name:'Penetration Tester'})
MERGE (c)-[:DISARANKAN_UNTUK]->(k);

MATCH (c:Cert {name:'CISSP'}), (k:Karir {name:'Security Manager'})
MERGE (c)-[:DISARANKAN_UNTUK]->(k);

// Tool → Skill
MATCH (t:Tool {name:'Wireshark'}), (s:Skill {name:'Networking'})
MERGE (t)-[:DIGUNAKAN_DALAM]->(s);

MATCH (t:Tool {name:'Burp Suite'}), (s:Skill {name:'Web Application Security'})
MERGE (t)-[:DIGUNAKAN_DALAM]->(s);

//6. merge data dupe : aktifkan apoc dulu
// Gabungkan Skill duplikat
MATCH (s:Skill)
WITH s.name AS name, collect(s) AS nodes
WHERE size(nodes) > 1
CALL apoc.refactor.mergeNodes(nodes, {properties: "combine", mergeRels: true})
YIELD node
RETURN node;

// Gabungkan Karir duplikat
MATCH (c:Karir)
WITH c.name AS name, collect(c) AS nodes
WHERE size(nodes) > 1
CALL apoc.refactor.mergeNodes(nodes, {properties: "combine", mergeRels: true})
YIELD node
RETURN node;

// Gabungkan Tool duplikat
MATCH (t:Tool)
WITH t.name AS name, collect(t) AS nodes
WHERE size(nodes) > 1
CALL apoc.refactor.mergeNodes(nodes, {properties: "combine", mergeRels: true})
YIELD node
RETURN node;

// Gabungkan Cert duplikat
MATCH (x:Cert)
WITH x.name AS name, collect(x) AS nodes
WHERE size(nodes) > 1
CALL apoc.refactor.mergeNodes(nodes, {properties: "combine", mergeRels: true})
YIELD node
RETURN node;

//7. tambahkan constraint agar tidak ada data dupe lagi!
CREATE CONSTRAINT skill_name IF NOT EXISTS
FOR (s:Skill)
REQUIRE s.name IS UNIQUE;

CREATE CONSTRAINT career_name IF NOT EXISTS
FOR (c:Karir)
REQUIRE c.name IS UNIQUE;

CREATE CONSTRAINT tool_name IF NOT EXISTS
FOR (t:Tool)
REQUIRE t.name IS UNIQUE;

CREATE CONSTRAINT cert_name IF NOT EXISTS
FOR (x:Cert)
REQUIRE x.name IS UNIQUE;

//8. bersihkan relasi dupe : 
// Hapus relasi duplikat antar node yang sama
MATCH (a)-[r:BUTUH]->(b)
WITH a,b,collect(r) AS rels
WHERE size(rels) > 1
FOREACH (r IN tail(rels) | DELETE r);

MATCH (a)-[r:LEADS_TO]->(b)
WITH a,b,collect(r) AS rels
WHERE size(rels) > 1
FOREACH (r IN tail(rels) | DELETE r);

MATCH (a)-[r:DIGUNAKAN_DALAM]->(b)
WITH a,b,collect(r) AS rels
WHERE size(rels) > 1
FOREACH (r IN tail(rels) | DELETE r);

MATCH (a)-[r:DISARANKAN_UNTUK]->(b)
WITH a,b,collect(r) AS rels
WHERE size(rels) > 1
FOREACH (r IN tail(rels) | DELETE r);

// Tambahan: hapus relasi duplikat lain yang mungkin muncul

// Learning path & dependency
MATCH (a)-[r:REQUIRES]->(b)
WITH a,b,collect(r) AS rels
WHERE size(rels) > 1
FOREACH (r IN tail(rels) | DELETE r);

MATCH (a)-[r:PREREQUISITE]->(b)
WITH a,b,collect(r) AS rels
WHERE size(rels) > 1
FOREACH (r IN tail(rels) | DELETE r);

// User session interest
MATCH (a)-[r:HAS_INTEREST]->(b)
WITH a,b,collect(r) AS rels
WHERE size(rels) > 1
FOREACH (r IN tail(rels) | DELETE r);

// Review (opsional)
MATCH (a)-[r:WROTE]->(b)
WITH a,b,collect(r) AS rels
WHERE size(rels) > 1
FOREACH (r IN tail(rels) | DELETE r);

MATCH (a)-[r:REVIEWS]->(b)
WITH a,b,collect(r) AS rels
WHERE size(rels) > 1
FOREACH (r IN tail(rels) | DELETE r);






