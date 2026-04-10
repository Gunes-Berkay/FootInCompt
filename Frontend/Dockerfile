FROM node:20-alpine

WORKDIR /app

COPY package*.json ./

RUN npm install

COPY . .

EXPOSE 5173

# We use --host so it's accessible outside the container wrapper
CMD ["npm", "run", "dev", "--", "--host"]
