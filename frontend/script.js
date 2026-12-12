const list = document.getElementById("taskList");
const input = document.getElementById("taskInput");
const form = document.getElementById("taskForm");

async function api(url, options = {}) {
    const response = await fetch(url, options);

    if (!response.ok) {
        throw new Error("Sikertelen API-kérés");
    }

    return response.json();
}

async function loadTasks() {
    const tasks = await api("/api/tasks");

    list.replaceChildren();

    document.getElementById("stats").textContent =
        `Összes: ${tasks.length} | Kész: ${
            tasks.filter(t => t.completed).length
        }`;

    tasks.forEach(task => {
        const li = document.createElement("li");
        const title = document.createElement("span");
        const check = document.createElement("input");
        const del = document.createElement("button");

        title.textContent = task.title;

        if (task.completed) {
            title.style.textDecoration = "line-through";
        }

        check.type = "checkbox";
        check.checked = task.completed;

        check.onchange = () => run(async () => {
            await api(`/api/tasks/${task.id}`, {
                method: "PATCH"
            });
            await loadTasks();
        });

        del.textContent = "Törlés";

        del.onclick = () => run(async () => {
            await api(`/api/tasks/${task.id}`, {
                method: "DELETE"
            });
            await loadTasks();
        });

        li.append(check, title, del);
        list.appendChild(li);
    });
}

async function run(action) {
    try {
        document.getElementById("error").textContent = "";
        await action();
    } catch (error) {
        document.getElementById("error").textContent =
            error.message;
    }
}

form.onsubmit = event => {
    event.preventDefault();

    run(async () => {
        await api("/api/tasks", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                title: input.value
            })
        });

        input.value = "";
        await loadTasks();
    });
};

run(loadTasks);
